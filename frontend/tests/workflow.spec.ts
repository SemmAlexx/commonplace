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

test("real local RAG, actual PDF page citations and source text", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Try the sample workspace" }),
  ).toBeEnabled({ timeout: 20000 });
  await page.screenshot({
    path: "test-results/empty-workspace.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Try the sample workspace" }).click();
  await expect(page.getByLabel("Use studio-handbook.pdf")).toBeEnabled({
    timeout: 20000,
  });
  await expect
    .poll(
      async () =>
        (await (await request.get("/api/documents")).json()).documents.filter(
          (d: any) => d.status === "ready",
        ).length,
    )
    .toBe(3);
  await expect(page.getByLabel("Use orbit-guide.md")).toBeChecked();
  const created = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/questions") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", {
      name: "What is the annual learning allowance?",
      exact: true,
    })
    .click();
  const pending = await (await created).json();
  await expect(page.locator(".answer-content")).toContainText("800", {
    timeout: 25000,
  });
  await expect(
    page.getByRole("button", { name: "Open citation 1", exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Open citation 1", exact: true })
    .click();
  const evidence = page.getByRole("complementary", { name: "Source evidence" });
  await expect(
    evidence.getByRole("heading", { name: "studio-handbook.pdf" }),
  ).toBeVisible();
  await expect(evidence.locator(".source-location")).toContainText("Page 2");
  await page.getByRole("button", { name: "Read full source page" }).click();
  await expect(page.locator(".page-text")).toContainText("USD 800");
  await page.evaluate(() => scrollTo(0, 0));
  await page.screenshot({
    path: "test-results/answer-evidence.png",
    fullPage: true,
  });
  const chat = await (
    await request.get("/api/conversations/" + pending.conversation_id)
  ).json();
  const answer = chat.messages[0];
  expect(answer.mode).toBe("local");
  expect(answer.status).toBe("answered");
  expect(answer.metrics.generator).toContain("Qwen3-1.7B");
  expect(answer.sources[0].page).toBe(2);
  await fs.writeFile(
    "../.artifacts/browser-answer.json",
    JSON.stringify(chat, null, 2),
  );
});

test("selected source scope refuses an answer that belongs to another document", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByLabel("Use studio-handbook.pdf")).toBeChecked();
  await page.getByLabel("Use studio-handbook.pdf").uncheck();
  await page.getByLabel("Use orbit-guide.md").uncheck();
  await page
    .getByRole("textbox", { name: "Ask a question about your documents" })
    .fill("What is the annual learning allowance?");
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(
    page.getByText("Not enough evidence", { exact: true }),
  ).toBeVisible({ timeout: 20000 });
});

test("uploads index real text, deduplicate bytes, and disclose unreadable PDFs", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Upload document", exact: true }),
  ).toBeEnabled();
  const file = page.getByLabel("Upload a document");
  await file.setInputFiles({
    name: "release-notes.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "The Atlas demonstration release is scheduled for 18 December. The synthetic release owner is the platform team.",
    ),
  });
  await expect(page.getByLabel("Use release-notes.txt")).toBeEnabled();
  const before = (await (await request.get("/api/documents")).json()).documents
    .length;
  await file.setInputFiles({
    name: "renamed.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "The Atlas demonstration release is scheduled for 18 December. The synthetic release owner is the platform team.",
    ),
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
  await page.screenshot({ path: "test-results/library.png", fullPage: true });
});

test("history reloads and downloads actual conversation evidence", async ({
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
    .last()
    .click();
  await expect(page.locator(".answer-content")).toContainText("800");
  await page
    .getByRole("button", { name: "Conversations", exact: true })
    .click();
  const download = page.waitForEvent("download");
  await page
    .getByRole("link", { name: /Export What is the annual learning allowance/ })
    .last()
    .click();
  const file = await download;
  const text = await fs.readFile((await file.path())!, "utf8");
  expect(text).toContain("Commonplace 1.2.0");
  expect(text).toContain("studio-handbook.pdf");
});

test("cancellation stays cancelled after the worker has time to finish", async ({
  page,
  request,
}) => {
  const docs = (
    await (await request.get("/api/documents")).json()
  ).documents.filter((d: any) => d.status === "ready");
  const pending = await (
    await request.post("/api/questions", {
      data: {
        question:
          "Explain all equipment, leave and refund policies with their exact numbers and details.",
        document_ids: docs.map((d: any) => d.id),
        mode: "local",
      },
    })
  ).json();
  const cancelled = await (
    await request.post("/api/messages/" + pending.id + "/cancel", { data: {} })
  ).json();
  expect(cancelled.status).toBe("cancelled");
  await page.goto("/");
  await page
    .getByRole("button", { name: "Conversations", exact: true })
    .click();
  await page
    .locator(".history-open")
    .filter({ hasText: "Explain all equipment" })
    .click();
  await expect(
    page.getByText("Cancelled. No generated answer was saved.", {
      exact: true,
    }),
  ).toBeVisible();
  await page.waitForTimeout(1800);
  expect(
    (
      await (
        await request.get("/api/conversations/" + pending.conversation_id)
      ).json()
    ).messages[0].status,
  ).toBe("cancelled");
});

test("document deletion removes its original, index and dependent conversation", async ({
  page,
  request,
}) => {
  const docs = (await (await request.get("/api/documents")).json()).documents;
  const doc = docs.find((d: any) => d.name === "release-notes.txt");
  const pending = await (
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
            await request.get("/api/conversations/" + pending.conversation_id)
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
      await request.get("/api/conversations/" + pending.conversation_id)
    ).status(),
  ).toBe(404);
});

test("a failed question is not automatically submitted again", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(page.getByLabel("Use studio-handbook.pdf")).toBeChecked();
  let posts = 0;
  await page.route("**/api/questions", (route) => {
    posts++;
    return route.abort();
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
  test(`responsive source workspace ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    await page
      .getByRole("button", { name: "Conversations", exact: true })
      .click();
    await page
      .locator(".history-open")
      .filter({ hasText: "What is the annual learning allowance?" })
      .last()
      .click();
    await page
      .getByRole("button", { name: "Open citation 1", exact: true })
      .click();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.evaluate(() => scrollTo(0, 0));
    if (width === 390)
      await page.screenshot({
        path: "test-results/mobile.png",
        fullPage: true,
      });
  });
