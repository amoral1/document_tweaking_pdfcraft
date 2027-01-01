### PDFCraft tooling for routine document augmentation

This is a workflow with included toolkit of helpers, and functions using
PDFcraft editing, read & write tools to assist in lite-editing of pdfs (optimal for resume tweaks, low Levenshtein Distance applications, etc. in Python, as initial part in agent orchcestration.


## Setup

1. Download `pdfcraft-cli-<ver>-macos-universal.zip` from the
   [PdfCraft releases page](https://github.com/storytold/pdfcraft/releases).
2. Put the `pdfcraft-cli` file in a `bin` folder.
3. Place a Routinely edited PDF in 'work'.

```
pdfcraft-agent/
├── pdfcraft_tool.py
├── bin/pdfcraft-cli
└── work/your_resume.pdf
```

## Usage

```bash
python3 pdfcraft_tool.py
```
or, you can also give the name straight away: `python3 pdfcraft_tool.py your_file/resume`

| Prompt | What to enter |
|---|---|
| `Enter pdf name` | A file in `work`, or a new name to create one |
| `Text for the new pdf` | Asked only for a new name |
| `Page number` | Enter for page 1 |
| `Paragraph number` | A number from the printed list. Enter for 2 |
| `New text` | The whole paragraph as you want it. Enter to cancel |
| `Words to underline` | Words exactly as they appear in the new text, or Enter for none |

An edit is saved as `work/<name>_<date>-<time>.pdf` and opened. The original base file is not changed.
