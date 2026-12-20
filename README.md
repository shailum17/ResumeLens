# ResumeLens

ResumeLens compares a resume with a job description and shows which revisions to consider before applying. Inspect the original lines behind a match, correct the extracted text, and download a PDF with the score breakdown and recommended edits.

The app uses Python, Streamlit, scikit-learn, Plotly, PyMuPDF, python-docx and ReportLab. It runs without API keys or a paid AI service.

![ResumeLens dashboard for the synthetic software engineer example with a 55.11 match score, five skills matched and four missing](docs/screenshots/dashboard.jpeg)

## Run locally

Tested with Python 3.12 on Windows. Run these commands in PowerShell from the repository root.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m streamlit run app.py --server.address=127.0.0.1
```

Open [the local app](http://127.0.0.1:8501). After setup, only the last command is needed if `$py` is still defined. To restart in a new PowerShell window, run `.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1`. Stop the server with Ctrl+C.

On macOS or Linux, use `python3 -m venv .venv` and run the install and Streamlit commands with `.venv/bin/python`.

## Try a comparison

1. Choose **Try sample resume** to load the [synthetic resume](samples/sample_resume.pdf) and [sample posting](samples/sample_jd.txt). An existing job description is preserved.
2. Read the editable preview and open **Review detected sections**. Check any headings or columns that the parser missed.
3. Open **Review skills** and confirm the seven required and two preferred skills. Move skills between groups by removing them from one and adding them to the other. Unassigned mentions are excluded from skill coverage.
4. Choose **Analyze resume**. The bundled example scores **55.11/100**. Five of seven required skills match. AWS and Docker are missing from the text. Neither preferred skill, CI/CD or Kubernetes, appears. React is an additional skill.
5. In **Skills**, select Git to check the supporting line. **Recommendations** suggests explaining where the candidate used Git because it appears only in the skills list.
6. Use **Edit inputs** to revise and compare again. Save the report under **Export** before choosing **Clear session**.

## How to read the score

| Component | Base weight | What it measures |
| --- | ---: | --- |
| Required skills | 40% | Unique required skills mentioned in the resume |
| Text similarity | 30% | Cosine similarity of TF-IDF vectors using single terms and adjacent pairs |
| Preferred skills | 10% | Unique preferred skills mentioned in the resume |
| Keyword coverage | 10% | Overlap with up to 15 frequent posting terms after removing skills and common words |
| Section completeness | 10% | Contact information, skills, education and experience detected or confirmed |

Each component contributes its percentage times its base weight divided by the total available weight. When only preferred skills are absent from the posting, the denominator is 90. A requested skill group with zero matches still counts. The dashboard and PDF use the same unrounded contributions before rounding the final total to two decimals.

For example, five of seven required skills give 71.43% coverage. With all five components available, that contributes 28.57 points. Summary, projects, certifications and profile links are optional checks.

**The score describes overlap between two documents.** A missing skill means ResumeLens found no matching mention. Review the evidence before editing. Neither the score nor its interpretation predicts screening or hiring outcomes.

## Inputs and privacy

- Upload a text-based PDF, DOCX or UTF-8/UTF-16 TXT file up to 5 MB. PDF page counts are shown when available. Scans require OCR before uploading.
- Review the preview for missing text, especially with multi-column layouts and complex Word documents. Extracted resumes are limited to 150,000 characters, PDFs to 100 pages, and expanded Word archives to 32 MB.
- English headings, skill aliases and cue phrases are heuristics. Verify mixed requirements, degree equivalence and years of experience manually. TF-IDF can miss paraphrases.
- The app processes files in memory on the machine running Streamlit. Local use keeps processing on your computer. Hosting the app sends uploads to that host. ResumeLens makes no external AI calls and has no saved candidate history.
- Keep real resumes outside the repository. Downloaded reports remain wherever you save them after clearing a session.

## Tests and development

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests exercise file validation, extraction, alias matching, scoring, report contents, uploads, corrections, rescoring and session clearing. [Architecture and verification notes](docs/architecture.md) describe the modules and the tested package versions.

For a hosted demo, use `app.py` as the entry point and `requirements.txt` for dependencies. Start with the synthetic example and review the host's data handling before accepting personal documents.
