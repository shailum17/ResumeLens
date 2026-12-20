# ResumeLens architecture

One Streamlit process serves the interface and runs the analysis. Each browser session has a separate draft and result. The analysis code in `src/` can run without the user interface.

## Data flow

1. `components/upload.py` passes uploaded bytes to `src/resume_parser.py`. The parser validates the format and extracts text. The original stays in memory while the user edits a separate preview.
2. `src/jd_parser.py` groups recognized skills using headings and sentence cues. It flags uncertain mentions and extracts lines about experience or qualifications for manual review.
3. `src/skill_extractor.py` matches the longest known variant first, preserving punctuation in names such as C++, C# and .NET. Resume evidence retains the first matching line per section and skill.
4. `src/preprocessing.py` standardizes skills and filters boilerplate. `src/similarity.py` fits a single TF-IDF vectorizer to both texts. The shared vocabulary includes unigrams and bigrams.
5. `src/scoring.py` combines the reviewed skill groups, keyword coverage, similarity and section checks in an `Analysis` object. `src/recommendations.py` builds suggestions from missing terms and the context of skill mentions.
6. `components/dashboard.py`, `src/visualization.py` and `src/report_generator.py` read that object. Changing inputs and analyzing again produces a new result. Clearing a session drops the draft and result and resets the file uploader.

## Maintenance

- Extend the skill vocabulary in `data/skills.json`, add variants to `data/aliases.json`, and add regression cases in `tests/test_skills.py`. Categories are used in the Plotly breakdown.
- Update `data/action_verbs.json` for additional action verbs. Rules and thresholds are explicit in the Python modules.
- Keep preview text and uploaded bytes out of global caches, logs and fixtures. Use synthetic inputs for tests and screenshots.
- The UI styles in `assets/styles.css` target named Streamlit containers and some widget selectors. Recheck the uploader, text areas, buttons and tabs after upgrading Streamlit.

## Verification environment

The working example was verified on Windows using Python 3.12.10 with the following direct dependencies. The version ranges in `requirements.txt` allow compatible updates.

| Package | Tested version |
| --- | --- |
| Streamlit | 1.68.0 |
| scikit-learn | 1.10.0 |
| PyMuPDF | 1.28.2 |
| python-docx | 1.2.0 |
| Plotly | 6.9.0 |
| ReportLab | 4.5.1 |
| pytest | 9.2.0 |

## Manual release check

Run the sample in a fresh session. Check that the dashboard and downloaded PDF agree on the total, each component, and the four missing skills. Edit the sample by adding a synthetic deployment bullet mentioning AWS and Docker. Reanalyze and verify that required coverage reaches 100%. Clear the session and verify that the filename, preview, posting and results disappear. Try an image-only PDF and confirm that the app requests OCR.
