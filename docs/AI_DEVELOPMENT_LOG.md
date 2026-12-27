# AI-assisted development log
Tool: ChatGPT. Student: Shrihari (1TE25CS277).

## Actual prompting record
- Supplied assigned problem statement #47, including database schema, mandatory stack and five features.
- Asked "so all these features are enough ?" ChatGPT proposed a dashboard, full CRUD, filters, validation, and chart.
- Asked "start". ChatGPT reviewed the laboratory instruction and report format, identifying the additional mandatory REST API and API-only database access, then implemented and tested the application.

## Evaluation of AI-generated decisions
FastAPI was selected for typed validation and generated API documentation. SQLite uses a single required table, constraints, and parameterized statements. Streamlit invokes HTTP routes rather than importing the repository. Tests cover empty states, analytics ties, case-insensitive cuisine grouping, CRUD, invalid inputs, SQL injection strings, persistence, and UI-to-API integration.

## Observed AI-generated issue and correction
Initial frontend used st.dataframe(..., use_container_width=True). Streamlit 1.56.0 emitted a deprecation warning during the passing UI test. Replaced the argument with width="stretch". Re-run the complete test suite to verify the modified UI.
The optional pytest package was unavailable; the standard-library unittest framework was used instead.

## Limitations
Local single-user application, no authentication, no cloud deployment, no recipe ingredients or instructions fields (outside mandatory schema). A GitHub URL and instructor details are pending. No invented errors or test results are included.
