"""Tell a job or internship posting apart from unrelated text before the model is asked."""
import re

JOB_WORDS = re.compile(
    r"\b(job|jobs|hiring|hire|vacanc\w*|opening|openings|intern\w*|recruit\w*|salary|stipend|ctc|lpa|"
    r"apply|applicants?|candidates?|interview\w*|resume|cv|joining|employ\w*|position|role|"
    r"work from home|part[- ]time|full[- ]time|freelanc\w*|apprentic\w*|trainee|fresher\w*|"
    r"earn\w*|income|offer letter|shift|experience\w*|qualif\w*|eligib\w*|volunteer\w*|"
    r"seeking|looking for|responsibilit\w*|requirements?|skills?|career\w*|opportunit\w*|"
    r"team|company|managers?|engineers?|developers?|designers?|assistants?|associates?|executives?|analysts?|"
    r"agent|operator|consultant|specialist|technician|staff|workers?|duties|commission|"
    r"naukri|kaam|bharti|vetan|tankha)\b",
    re.I,
)
NOT_A_POSTING = {
    "verdict": "flag",
    "risk": {"score": 50, "level": "medium"},
    "reasons": [
        {
            "code": "not_a_posting",
            "label": "Not a job posting",
            "detail": "This text does not read like a job or internship posting. Paste the full posting, "
            "offer message or recruiter email to check it.",
        }
    ],
}


def looks_like_posting(text):
    return bool(JOB_WORDS.search(text))
