"""Build the original text-only, three-page fixture without third-party assets."""
from pathlib import Path
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

PAGES = [
    ["Northstar Studio / Team handbook", "SYNTHETIC DEMONSTRATION / Version 1.0", "", "Working together", "Core collaboration hours: 10:00-15:00 UTC, Monday to Thursday.", "Friday is focused work time, with no recurring Friday meetings.", "The operations lead assigns an onboarding buddy on the first day.", "Security orientation is completed before project access."],
    ["Northstar Studio / Team handbook", "SYNTHETIC DEMONSTRATION / Page 2", "", "Equipment and expenses", "The annual learning allowance is USD 800 per teammate.", "Courses and books qualify for the learning allowance.", "Conference travel needs separate approval from the operations lead.", "Expense receipts are submitted within 21 calendar days of purchase.", "The equipment refresh cycle is 36 months.", "Loaned equipment is returned within seven calendar days after departure."],
    ["Northstar Studio / Team handbook", "SYNTHETIC DEMONSTRATION / Page 3", "", "Leave", "Vacation requests are submitted ten business days in advance.", "The operations lead approves leave requests.", "This handbook does not define salaries or Wi-Fi credentials."],
]


def build():
    writer = PdfWriter()
    for index, lines in enumerate(PAGES, 1):
        page = writer.add_blank_page(width=595, height=842)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
        commands = ["BT /F1 12 Tf 55 770 Td 24 TL"]
        for line in lines:
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(f"({escaped}) Tj T*")
        commands.extend(["ET", f"BT /F1 10 Tf 55 45 Td (Synthetic fixture - {index} / 3) Tj ET"])
        stream = DecodedStreamObject()
        stream.set_data("\n".join(commands).encode("ascii"))
        page[NameObject("/Contents")] = writer._add_object(stream)
    writer.add_metadata({"/Title": "Northstar Studio - Synthetic Team Handbook", "/Author": "Commonplace demo", "/Subject": "Original synthetic portfolio fixture"})
    path = Path(__file__).resolve().parents[1] / "examples/studio-handbook.pdf"
    with path.open("wb") as output:
        writer.write(output)


if __name__ == "__main__":
    build()
