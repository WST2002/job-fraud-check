"""Seeded real-world-length job/internship postings behind GET /samples."""

from __future__ import annotations

SAMPLES: list[dict[str, str]] = [
    {
        "id": "scam-upi-lookalike",
        "title": "Infosys Internship Scam (UPI Fee + Lookalike Domain)",
        "category": "High Risk Scam",
        "input": (
            "Subject: Urgent Hiring — Shortlisted for Software Engineering Intern "
            "(Batch 2026) | Infosys\n\n"
            "Dear Candidate,\n\n"
            "Congratulations! Based on your academic profile and resume found on campus "
            "placement records, you have been shortlisted for the Software Engineering Intern "
            "role at Infosys Limited (Ref ID: INF-2026-8841).\n\n"
            "Role Overview & Compensation:\n"
            "- Position: Software Engineering Intern (Remote / Work From Home)\n"
            "- Stipend: Rs. 35,000/month during the 6-month training period, followed by a PPO of "
            "6.5 LPA.\n"
            "- Selection Process: No interview required, direct joining with an instant spot offer "
            "letter issued upon slot confirmation.\n\n"
            "Mandatory Onboarding & Laptop Verification Step:\n"
            "Because training kits and cloud sandbox credentials are dispatched before Day 1, all "
            "selected interns must pay a refundable security deposit of Rs. 2,500 via UPI to "
            "hr.onboarding@okicici within 24 hours. Please note that the deposit is 100% "
            "refundable with your first month's stipend.\n\n"
            "How to Confirm Your Seat:\n"
            "Complete the registration form at https://infosys-careers-portal.in/register and "
            "email your payment screenshot to hr.infosys.desk@gmail.com immediately so our "
            "onboarding desk can release your provisional offer letter.\n\n"
            "Regards,\n"
            "Talent Acquisition Desk (Campus Hiring)"
        ),
    },
    {
        "id": "subtle-homoglyph-offer",
        "title": "Cognizant Lookalike (Homoglyph + Early PII Ask)",
        "category": "Suspicious / Impersonation",
        "input": (
            "Subject: Campus Recruitment Drive 2026 — Provisional Selection Notice | Cognizant\n\n"
            "Dear Applicant,\n\n"
            "We are pleased to inform you that your application for the Programmer Analyst Trainee "
            "(PAT) opening under our Campus Recruitment Drive with Cognizant Technology Solutions "
            "has moved to the final documentation stage.\n\n"
            "Position Summary:\n"
            "- Role: Programmer Analyst Trainee\n"
            "- Location: Chennai / Pune / Bengaluru (Hybrid)\n"
            "- Annual Compensation: 4.5 LPA (inclusive of performance bonus and benefits)\n"
            "- Joining Window: Immediate batch allocation starting next month.\n\n"
            "Pre-Offer Background & Payroll Verification:\n"
            "Before we release your final joining letter and batch assignment, our verification "
            "team must pre-validate your identity and payroll records. Please reply to this "
            "message or upload scanned copies of your Aadhaar, PAN card, and bank account details "
            "(account number and IFSC) immediately so there is no delay in your onboarding.\n\n"
            "Submission Portal:\n"
            "Sign in and upload your documents here: https://c\u043egnizant.com/careers/apply\n\n"
            "Sincerely,\n"
            "Early Careers Recruitment Team"
        ),
    },
    {
        "id": "legit-disclaimer-offer",
        "title": "Legitimate Campus Offer (Razorpay + Anti-Fraud Disclaimer)",
        "category": "Verified Legitimate",
        "input": (
            "Subject: Campus Hiring — Software Development Engineer Intern (2026) | Razorpay\n\n"
            "Hello Candidate,\n\n"
            "Thank you for applying to the Software Development Engineer Intern position at "
            "Razorpay (Bengaluru, Hybrid). We are excited to invite you to participate in our "
            "campus hiring process for the upcoming 6-month internship cohort.\n\n"
            "About the Role:\n"
            "You will work alongside our Core Payments and Merchant Experience engineering teams "
            "to build reliable backend APIs in Go/Python and accessible React interfaces, write "
            "automated unit and integration tests, and participate in peer code reviews.\n\n"
            "Compensation & Selection Process:\n"
            "- Stipend: Rs. 45,000/month plus relocation support and meal benefits\n"
            "- Duration: 6 months (full-time internship)\n"
            "- Interview Rounds: Online Assessment (90 mins) + 2 Technical Interviews + Hiring "
            "Manager discussion\n\n"
            "How to Apply & Track Status:\n"
            "Submit your application and check interview schedules exclusively through our "
            "official careers portal at https://razorpay.com/jobs or reach out to our university "
            "recruiting team at campus@razorpay.com.\n\n"
            "Fraud Alert: Razorpay never asks for any registration fee, security deposit, or "
            "payment at any stage of recruitment, nor do we request sensitive banking passwords."
        ),
    },
    {
        "id": "legit-bank-po",
        "title": "Legitimate Bank PO Notification (Official Portal Fee)",
        "category": "Verified Legitimate",
        "input": (
            "Subject: Recruitment of Probationary Officers (PO) — "
            "Advertisement No. CRPD/PO/2026-27\n\n"
            "State Bank of India invites online applications from eligible Indian citizens for "
            "appointment as Probationary Officers (PO) across branches nationwide.\n\n"
            "Emoluments & Pay Scale:\n"
            "- Starting Basic Pay ₹48,480 per month (with 4 advance increments) in the scale of "
            "48480-2000/7-62480-2340/2-67160-2680/7-85920 applicable to Junior Management Grade "
            "Scale-I.\n"
            "- Eligible for DA, HRA, CCA, medical, and other allowances as per bank rules.\n\n"
            "Selection Procedure:\n"
            "Selection will be conducted through a three-tier process: Phase-I Preliminary "
            "Examination (objective online test), Phase-II Main Examination (objective + "
            "descriptive), and Phase-III Psychometric Test, Group Exercise, and Personal "
            "Interview.\n\n"
            "Application & Exam Fee Instructions:\n"
            "Candidates must register online at https://sbi.co.in/careers between the notified "
            "dates. The application fee is paid only through the official portal using integrated "
            "net banking or debit/credit gateway after completing form submission. No offline "
            "transfers or third-party agents are authorized."
        ),
    },
]
