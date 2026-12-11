// Source-quotes release gate: actual ONNX/FTS retrieval, real files and persisted state.
// The independent MLX suite remains workflow.spec.ts and requires Apple Silicon/Metal.
import { test, expect, type Page } from "@playwright/test";
import fs from "node:fs/promises";
const errors = new WeakMap<Page, string[]>();
test.beforeEach(async ({ page }) => {
  const list: string[] = [];
  errors.set(page, list);
  page.on("pageerror", (e) => list.push(e.message));
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === "http://127.0.0.1:8903")
      return route.continue();
    list.push("Unexpected external browser request");
    return route.abort();
  });
});
test.afterEach(async ({ page }) => expect(errors.get(page)).toEqual([]));
test("real PDF evidence, source quotes and original download", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Try the sample workspace", exact: true })
    .click();
  await expect(page.getByLabel("Use studio-handbook.pdf")).toBeEnabled({
    timeout: 30000,
  });
  await expect
    .poll(
      async () =>
        (await (await request.get("/api/documents")).json()).documents.filter(
          (d: any) => d.status === "ready",
        ).length,
    )
    .toBe(3);
  await expect(page.getByLabel("Answer mode")).toHaveValue("quotes");
  await page
    .getByRole("button", {
      name: "What is the annual learning allowance?",
      exact: true,
    })
    .click();
  await expect(page.locator(".answer-content")).toContainText("USD 800");
  await page
    .getByRole("button", {
      name: "Inspect source 1 for What is the annual learning allowance?",
      exact: true,
    })
    .click();
  await expect(page.locator(".source-location")).toContainText("Page 2");
  await page.getByRole("button", { name: "Read full source page" }).click();
  await expect(page.locator(".page-text")).toContainText("USD 800");
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download original document" }).click();
  const file = await download;
  expect(
    (await fs.readFile((await file.path())!)).subarray(0, 5).toString(),
  ).toBe("%PDF-");
});
test("selected document scope is retained in persisted question evidence", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await page.getByLabel("Use studio-handbook.pdf").uncheck();
  await page.getByLabel("Use orbit-guide.md").uncheck();
  const submitted = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/questions") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", {
      name: "When can an annual subscription be refunded?",
      exact: true,
    })
    .click();
  const message = await (await submitted).json();
  await expect(page.locator(".answer-content")).toContainText("14");
  const chat = await (
    await request.get("/api/conversations/" + message.conversation_id)
  ).json();
  expect(chat.messages[0].mode).toBe("quotes");
  expect(
    chat.messages[0].sources.every((s: any) => s.name === "support-policy.md"),
  ).toBe(true);
  expect(chat.messages[0].sources.length).toBeGreaterThan(0);
});
test("real uploads, byte duplicate and parse error", async ({
  page,
  request,
}) => {
  await page.goto("/");
  const file = page.getByLabel("Upload a document");
  const buffer = Buffer.from(
    "The Atlas demonstration release is scheduled for 18 December. The synthetic release owner is the platform team.",
  );
  await file.setInputFiles({
    name: "release-notes.txt",
    mimeType: "text/plain",
    buffer,
  });
  await expect(page.getByLabel("Use release-notes.txt")).toBeEnabled();
  const before = (await (await request.get("/api/documents")).json()).documents
    .length;
  await file.setInputFiles({
    name: "renamed.txt",
    mimeType: "text/plain",
    buffer,
  });
  await expect(page.getByRole("status")).toContainText(
    "already in your library",
  );
  expect(
    (await (await request.get("/api/documents")).json()).documents.length,
  ).toBe(before);
  await file.setInputFiles({
    name: "unreadable.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("not a PDF"),
  });
  await page
    .getByRole("button", { name: "Document library", exact: true })
    .click();
  await expect(
    page.getByText("The file does not have a PDF signature.", { exact: true }),
  ).toBeVisible();
  await page.getByRole("textbox", { name: "Search library" }).fill("studio");
  await expect(
    page.getByRole("heading", { name: "studio-handbook.pdf", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "release-notes.txt", exact: true }),
  ).toHaveCount(0);
});
test("history reload and portable JSON contain actual citations", async ({
  page,
}) => {
  await page.goto("/");
  await page.reload();
  await page
    .getByRole("button", { name: "Conversations", exact: true })
    .click();
  await page
    .locator(".history-open")
    .filter({ hasText: "What is the annual learning allowance?" })
    .click();
  await expect(page.locator(".answer-content")).toContainText("800");
  await page
    .getByRole("button", { name: "Conversations", exact: true })
    .click();
  const download = page.waitForEvent("download");
  await page
    .getByRole("link", { name: /Export What is the annual learning allowance/ })
    .click();
  const file = await download;
  const evidence = await fs.readFile((await file.path())!, "utf8");
  expect(evidence).toContain("Commonplace 1.2.0");
  expect(evidence).toContain("studio-handbook.pdf");
  expect(evidence).toContain('"quotes"');
});
test("source-quotes installation does not offer unavailable generation", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(page.getByLabel("Answer mode")).toHaveValue("quotes");
  expect(
    await page.getByLabel("Answer mode").locator("option").allTextContents(),
  ).toEqual(["Source quotes"]);
  const health = await (await request.get("/api/health")).json();
  expect(health.models.generator).toBeFalsy();
});
test("document removal deletes its original and dependent conversation", async ({
  page,
  request,
}) => {
  const docs = (await (await request.get("/api/documents")).json()).documents;
  const doc = docs.find((d: any) => d.name === "release-notes.txt");
  const message = await (
    await request.post("/api/questions", {
      data: {
        question: "When is the release scheduled?",
        document_ids: [doc.id],
        mode: "quotes",
      },
    })
  ).json();
  await expect
    .poll(
      async () =>
        (
          await (
            await request.get("/api/conversations/" + message.conversation_id)
          ).json()
        ).messages[0].status,
    )
    .toBe("answered");
  await page.goto("/");
  await page
    .getByRole("button", { name: "Document library", exact: true })
    .click();
  page.once("dialog", (dialog) => dialog.accept());
  await page
    .getByRole("button", { name: "Remove release-notes.txt", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText("were removed");
  expect(
    (await request.get("/api/documents/" + doc.id + "/download")).status(),
  ).toBe(404);
  expect(
    (
      await request.get("/api/conversations/" + message.conversation_id)
    ).status(),
  ).toBe(404);
});
test("failed question is not silently repeated", async ({ page }) => {
  await page.goto("/");
  let posts = 0;
  await page.route("**/api/questions", (r) => {
    posts++;
    return r.abort();
  });
  await page
    .getByRole("textbox", { name: "Ask a question about your documents" })
    .fill("What is the learning allowance?");
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Check history before repeating",
  );
  await page.waitForTimeout(1600);
  expect(posts).toBe(1);
});
for (const width of [320, 390, 768, 1440])
  test(`source workspace and all sections at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    await page
      .getByRole("button", { name: "Conversations", exact: true })
      .click();
    await page
      .locator(".history-open")
      .filter({ hasText: "What is the annual learning allowance?" })
      .click();
    await page
      .getByRole("button", {
        name: "Inspect source 1 for What is the annual learning allowance?",
        exact: true,
      })
      .click();
    for (const name of [
      "Ask your knowledge",
      "Document library",
      "Conversations",
    ]) {
      await page.getByRole("button", { name, exact: true }).click();
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
    }
  });
