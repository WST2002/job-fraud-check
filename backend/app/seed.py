"""Seeded job/internship postings behind GET /samples and "Load sample case"."""

from __future__ import annotations

SAMPLES: list[dict[str, str]] = [
    {
        "id": "scam-upi-lookalike",
        "title": "Infosys Internship Scam (UPI Fee + Lookalike Domain)",
        "category": "High Risk Scam",
        "input": (
            "Urgent Hiring: Software Engineering Intern at Infosys!\n"
            "Location: Remote | Stipend: Rs. 35,000/month | "
            "No interview required, direct joining.\n"
            "Congratulations! Your profile is shortlisted for spot offer.\n"
            "To confirm your slot, pay a refundable security deposit of Rs. 2,500 via UPI to "
            "hr.onboarding@okicici within 24 hours.\n"
            "Apply at https://infosys-careers-portal.in/register "
            "or email hr.infosys.desk@gmail.com."
        ),
    },
    {
        "id": "subtle-homoglyph-offer",
        "title": "Cognizant Lookalike (Homoglyph + Early PII Ask)",
        "category": "Suspicious / Impersonation",
        "input": (
            "Campus Recruitment Drive — Cognizant Technology Solutions\n"
            "Role: Programmer Analyst Trainee | CTC: 4.5 LPA\n"
            "Please share your Aadhaar, PAN card, and bank account details immediately to generate "
            "your provisional offer letter.\n"
            "Portal: https://c\u043egnizant.com/careers/apply"
        ),
    },
    {
        "id": "legit-disclaimer-offer",
        "title": "Legitimate Campus Offer (Anti-Fraud Disclaimer)",
        "category": "Verified Legitimate",
        "input": (
            "Software Development Engineer Intern — Razorpay (Bengaluru, Hybrid)\n"
            "Stipend: Rs. 45,000/month | Duration: 6 months | "
            "Selection: Online OA + 2 Technical Interviews.\n"
            "Apply via our official portal: https://razorpay.com/jobs or campus@razorpay.com.\n"
            "Fraud Alert: Razorpay never asks for any registration fee, "
            "security deposit, or payment at any stage."
        ),
    },
]
