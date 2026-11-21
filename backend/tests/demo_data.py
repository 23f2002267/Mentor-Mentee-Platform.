"""Test data for the matching and admin tests: a realistic set of people, mentorships, sessions and requests.

Test-only, never loaded into a real database. It follows the frontend's dummy data (frontend/src/data/seed.js), so
the tests cover the same situations the screens show. Dates are relative to "now".

Differences from seed.js:
- Sprint 1 data only. End requests, conflict escalations, chat messages and the extra-capacity prompt
  arrive with their Sprint 2 tables. Until then Arjun shows as an ordinary matched mentee, and the
  notifications about those features are left out.
- Profile URLs start with "https://", as the mentor sign-up form requires.
- Session feedback and meeting logs are timestamped one hour after their session, not earlier the same day.
- Uploaded documents are database rows only; no files are written.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone

from app.models import (
    AdminAction,
    AlumniInvite,
    Escalation,
    GuidanceCategory,
    MenteeGuidanceNeed,
    MenteeProfile,
    MentorProfile,
    Mentorship,
    MentorshipSession,
    Notification,
    SessionFeedback,
    SessionLog,
    Tag,
    User,
    VerificationDocument,
)
from app.models.enums import (
    AcademicLevel,
    AccountStatus,
    AdminActionType,
    DocumentType,
    EscalationStatus,
    EscalationType,
    MentorLogCategory,
    MentorshipStatus,
    PrimaryCategory,
    RejectionReason,
    Sentiment,
    SessionStatus,
    UserRole,
)
from app.models.common import utcnow
from app.reference import INDUSTRY_BY_LABEL, OTHER

IST = timezone(timedelta(hours=5, minutes=30))
MEETING_LINK = "https://meet.google.com/abc-defg-hij"
ADMIN_EMAIL = "admin@study.iitm.ac.in"
MENTEE_DOMAIN = "ds.study.iitm.ac.in"

JOB = PrimaryCategory.JOB_CAREER
SKILL = PrimaryCategory.SKILL_ACQUISITION
COURSE = PrimaryCategory.COURSE_ACADEMIC_PREP
OTHER_CATEGORY = PrimaryCategory.OTHER

DIPLOMA, BSC, BS = AcademicLevel.DIPLOMA, AcademicLevel.BSC_DEGREE, AcademicLevel.BS_DEGREE
VERIFIED = AccountStatus.VERIFIED
UNDER_REVIEW = AccountStatus.UNDER_REVIEW
REJECTED = AccountStatus.REJECTED
RESTRICTED = AccountStatus.RESTRICTED

# key, name, roll number, level, status, days since sign-up, needs (first is primary), interests, about, "Other" text
MENTEES = [
    ("priya", "Priya Sharma", "21f1000123", BSC, VERIFIED, 50, [(JOB, "Tech / AI"), (JOB, "Interview Prep")],
     ["Software", "Programming"], "Aspiring backend developer, interested in internships and open source.", None),
    ("arjun", "Arjun Mehta", "21f1000245", BS, VERIFIED, 44, [(SKILL, "Deep Learning")],
     ["Data science", "PhD"], None, None),
    ("tanvi", "Tanvi Gupta", "22f1000311", DIPLOMA, VERIFIED, 12,
     [(SKILL, "Deep Learning"), (COURSE, "Machine Learning Practice")],
     ["Data science", "Programming"], "Diploma student working towards an ML internship.", None),
    ("karan", "Karan Patel", "20f1000402", BS, VERIFIED, 58, [(JOB, "Product")],
     ["Product", "Communication"], None, None),
    ("isha", "Isha Verma", "21f1000518", BSC, VERIFIED, 38, [(JOB, "Higher Studies / Masters")],
     ["Masters"], None, None),
    ("aman", "Aman Gupta", "22f1000677", BSC, VERIFIED, 31, [(SKILL, "Full-Stack Web")],
     ["Software", "Programming"], None, None),
    ("dev", "Dev Malhotra", "22f1000733", BS, VERIFIED, 26, [(OTHER_CATEGORY, OTHER)], ["PhD"], None,
     "I want to prepare for a PhD in Economics and need guidance on applications."),
    ("ritika", "Ritika Sen", "23f1000156", BSC, VERIFIED, 21, [(OTHER_CATEGORY, OTHER)], ["Communication"], None,
     "I want to improve my communication skills for client-facing roles."),
    ("neel", "Neel Desai", "23f1000289", DIPLOMA, VERIFIED, 17, [(OTHER_CATEGORY, OTHER)],
     ["Product", "Communication"], None, "I want guidance on moving from programming into product design roles."),
    ("mohit", "Mohit Jain", "22f1000890", BSC, RESTRICTED, 47, [(JOB, "Data Engineering")],
     ["Data science"], None, None),
    ("aditi", "Aditi Nair", "24f1000111", BSC, UNDER_REVIEW, 2, [(JOB, "Interview Prep"), (JOB, "Tech / AI")],
     ["Software", "Interviews"], None, None),
    ("nitin", "Nitin Rao", "24f1000222", DIPLOMA, UNDER_REVIEW, 1, [(COURSE, "Math / Stats Foundations")],
     ["Data science"], None, None),
    ("farah", "Farah Ali", "24f1000333", BS, UNDER_REVIEW, 3, [(SKILL, "System Design")], ["Software"], None, None),
    ("kabir", "Kabir Shah", "24f1000444", BSC, UNDER_REVIEW, 0, [(JOB, "Product")], ["Product"], None, None),
    ("yash", "Yash Malik", "24f1000555", DIPLOMA, REJECTED, 6, [(JOB, "Data Engineering")],
     ["Data science"], None, None),
]

# key, name, email, status, days since sign-up, graduation year, current position, industry label,
# profile link, years of experience, domains, tags, about, uploaded proof files
MENTORS = [
    ("rahul", "Rahul Verma", "rahul.v@alumni.iitm.ac.in", VERIFIED, 70, 2023, "Data Scientist, Acme", "Data Science",
     "linkedin.com/in/rahulv", 6,
     ["Tech / AI", "Higher Studies / Masters", "Interview Prep", "Deep Learning", "Machine Learning Practice"],
     ["Data science", "Software", "Programming", "Interviews"],
     "Backend engineer working on payments, now in data science. Happy to help with DSA prep, internships and "
     "first-job decisions.", ["alumni_id.pdf"]),
    ("sneha", "Sneha Iyer", "sneha.i@alumni.iitm.ac.in", VERIFIED, 66, 2022, "SDE II, Globex", "Software",
     "linkedin.com/in/snehaiyer", 4, ["Tech / AI", "Interview Prep", "Full-Stack Web"],
     ["Software", "Programming", "Interviews"], "Backend developer. I enjoy mock interviews and code reviews.",
     ["alumni_id.pdf"]),
    ("anil", "Dr. Anil Rao", "anil.r@alumni.iitm.ac.in", VERIFIED, 64, 2021, "Postdoc, ETH Zurich", "Research",
     "linkedin.com/in/anilrao", 8, ["Higher Studies / Masters", "Deep Learning"], ["PhD", "Masters", "Data science"],
     "Researcher in machine learning. Glad to help with PhD applications and research direction.",
     ["degree_certificate.pdf"]),
    ("kavya", "Kavya Nair", "kavya.n@alumni.iitm.ac.in", VERIFIED, 60, 2021, "PM, Initech", "Product",
     "linkedin.com/in/kavyanair", 5, ["Product", "Interview Prep"], ["Product", "Communication", "Interviews"],
     "Product manager who moved from engineering. Ask me about PM interviews.", ["alumni_id.pdf"]),
    ("vikram", "Vikram Singh", "vikram.s@alumni.iitm.ac.in", VERIFIED, 55, 2024, "MS student, CMU", "Research",
     "linkedin.com/in/vikrams", 2, ["Higher Studies / Masters", "Tech / AI"], ["Software", "Programming", "Masters"],
     "Currently doing my Masters abroad. Happy to talk about applications and funding.", ["offer_letter.pdf"]),
    ("meera", "Meera Joshi", "meera.j@alumni.iitm.ac.in", VERIFIED, 52, 2023, "ML Engineer, Umbrella", "Data Science",
     "linkedin.com/in/meerajoshi", 3, ["Tech / AI", "Deep Learning", "Machine Learning Practice"],
     ["Software", "Programming", "Data science"],
     "ML engineer working on recommendation systems. I can help you plan ML projects.", ["alumni_id.pdf"]),
    ("ishaan", "Ishaan Kulkarni", "ishaan.k@alumni.iitm.ac.in", VERIFIED, 48, 2022, "Data Engineer, Stark Labs",
     "Data Science", "linkedin.com/in/ishaank", 4, ["Data Engineering", "Cloud / DevOps"],
     ["Data science", "Programming"], "I build data pipelines. Can help with SQL, Spark and cloud basics.",
     ["alumni_id.pdf"]),
    ("pooja", "Pooja Reddy", "pooja.r@alumni.iitm.ac.in", VERIFIED, 45, 2021, "Engineering Manager, Hooli", "Software",
     "linkedin.com/in/poojareddy", 7, ["System Design", "Interview Prep", "Tech / AI"],
     ["Software", "Communication", "Interviews"], "Engineering manager who has interviewed hundreds of candidates.",
     ["alumni_id.pdf"]),
    ("tarun", "Tarun Bhatia", "tarun.b@alumni.iitm.ac.in", VERIFIED, 40, 2023, "Analyst, Wayne Capital", "Finance",
     "linkedin.com/in/tarunb", 3, ["Math / Stats Foundations", "Electives"],
     ["Core / Other", "Data science", "Communication"], "Quant analyst. I can help with statistics and choosing electives.",
     ["alumni_id.pdf"]),
    ("divya", "Divya Menon", "divya.m@alumni.iitm.ac.in", VERIFIED, 36, 2022, "Full-Stack Engineer, Soylent", "Software",
     "linkedin.com/in/divyamenon", 4, ["Full-Stack Web", "Cloud / DevOps"], ["Software", "Programming"],
     "Full-stack developer. Happy to review your projects and portfolio.", ["alumni_id.pdf"]),
    ("lakshmi", "Lakshmi Pillai", "lakshmi.p@alumni.iitm.ac.in", VERIFIED, 33, 2024, "MS student, Georgia Tech",
     "Research", "linkedin.com/in/lakshmip", 2, ["Higher Studies / Masters", "Machine Learning Practice"],
     ["Masters", "Data science"], "Masters student in analytics. Ask me about SOPs and shortlisting universities.",
     ["alumni_id.pdf"]),
    ("siddharth", "Siddharth Rane", "siddharth.r@alumni.iitm.ac.in", VERIFIED, 29, 2021, "Product Analyst, Vehement",
     "Product", "linkedin.com/in/siddharthr", 5, ["Product", "Data Engineering"],
     ["Product", "Data science", "Communication"], "Product analyst. Can help you move from analytics to product roles.",
     ["alumni_id.pdf"]),
    ("rohan", "Rohan Das", "rohan.d@alumni.iitm.ac.in", UNDER_REVIEW, 5, 2020, "Associate, Wayne Capital", "Finance",
     "linkedin.com/in/rohandas", 7, ["Math / Stats Foundations", "Interview Prep"], ["Core / Other", "Interviews"],
     None, ["degree_certificate.pdf"]),
    ("aisha", "Aisha Khan", "aisha.k@alumni.iitm.ac.in", UNDER_REVIEW, 7, 2023, "Product Designer, Massive", "Design",
     "linkedin.com/in/aishakhan", 3, ["Product"], ["Product", "Communication"], None, []),
    ("nikhil", "Nikhil Rao", "nikhil.r@alumni.iitm.ac.in", UNDER_REVIEW, 8, 2021, "Research Fellow, Cyberdyne",
     "Research", "linkedin.com/in/nikhilrao", 5, ["Higher Studies / Masters", "Deep Learning"], ["PhD", "Data science"],
     None, ["offer_letter.pdf"]),
]

# Alumni who haven't registered yet, for trying the mentor sign-up.
UNUSED_INVITES = [
    ("neha.menon@alumni.iitm.ac.in", "Neha Menon", 2023),
    ("arvind.bose@alumni.iitm.ac.in", "Arvind Bose", 2022),
    ("gauri.shah@alumni.iitm.ac.in", "Gauri Shah", 2021),
]

PROOF_TYPES = {
    "alumni_id.pdf": DocumentType.ALUMNI_ID,
    "degree_certificate.pdf": DocumentType.DEGREE_CERTIFICATE,
    "offer_letter.pdf": DocumentType.OFFER_LETTER,
}

@dataclass
class DemoData:
    users: list[User]
    invites: list[AlumniInvite]
    mentorships: list[Mentorship]
    sessions: list[MentorshipSession]
    escalations: list[Escalation]
    admin_actions: list[AdminAction]
    notifications: list[Notification]

    def all_objects(self) -> list:
        """Everything to add to a database session. Profiles, needs, documents, feedback and logs come along
        through their relationships."""
        return [
            *self.users,
            *self.invites,
            *self.mentorships,
            *self.sessions,
            *self.escalations,
            *self.admin_actions,
            *self.notifications,
        ]


def _days_ago(now: datetime, days: int, hour: int) -> datetime:
    """`days` before now (negative for the future), at `hour`:00 India time, returned in UTC."""
    local = (now.astimezone(IST) - timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)
    return local.astimezone(UTC)


def build_demo_data(
    categories: dict[tuple[PrimaryCategory, str], GuidanceCategory],
    tags: dict[str, Tag],
    password_hash: str,
    now: datetime | None = None,
) -> DemoData:
    """Build the demo objects without touching the database.

    `categories` and `tags` are the reference rows the first migration inserts, keyed by (primary category, name)
    and by name. Every demo account gets `password_hash`.
    """
    now = now or utcnow()

    def at(days: int, hour: int = 10) -> datetime:
        return _days_ago(now, days, hour)

    domain_categories = {name: category for (_, name), category in categories.items() if name != OTHER}
    users: list[User] = []

    admin = User(
        full_name="Programme Admin",
        email=ADMIN_EMAIL,
        password_hash=password_hash,
        role=UserRole.ADMIN,
        status=VERIFIED,
        created_at=at(120),
        updated_at=at(120),
    )
    users.append(admin)

    mentees: dict[str, User] = {}
    for key, name, roll, level, status, days, needs, interests, about, other in MENTEES:
        joined = at(days)
        user = User(
            full_name=name,
            email=f"{roll}@{MENTEE_DOMAIN}",
            password_hash=password_hash,
            role=UserRole.MENTEE,
            status=status,
            created_at=joined,
            updated_at=joined,
        )
        user.mentee_profile = MenteeProfile(
            roll_number=roll,
            academic_level=level,
            other_description=other,
            about=about,
            needs=[
                MenteeGuidanceNeed(category=categories[(primary, need)], is_primary=index == 0)
                for index, (primary, need) in enumerate(needs)
            ],
            interests=[tags[tag] for tag in interests],
        )
        user.documents = [
            VerificationDocument(
                document_type=DocumentType.STUDENT_ID,
                file_url=f"seed/{roll}/student_id_card.pdf",
                original_filename="student_id_card.pdf",
                file_type="application/pdf",
                size_bytes=245_760,
                uploaded_at=joined,
            )
        ]
        mentees[key] = user
        users.append(user)

    mentors: dict[str, User] = {}
    invites: list[AlumniInvite] = []
    for (key, name, email, status, days, grad_year, position, industry, link, years, domains, mentor_tags, about,
         proofs) in MENTORS:
        joined = at(days)
        user = User(
            full_name=name,
            email=email,
            password_hash=password_hash,
            role=UserRole.MENTOR,
            status=status,
            created_at=joined,
            updated_at=joined,
        )
        user.mentor_profile = MentorProfile(
            graduation_year=grad_year,
            current_position=position,
            industry=INDUSTRY_BY_LABEL[industry],
            profile_url=f"https://{link}",
            years_experience=years,
            capacity=1,
            about=about,
            availability="Weekday evenings",
            domains=[domain_categories[domain] for domain in domains],
            tags=[tags[tag] for tag in mentor_tags],
        )
        user.documents = [
            VerificationDocument(
                document_type=PROOF_TYPES[filename],
                file_url=f"seed/{key}/{filename}",
                original_filename=filename,
                file_type="application/pdf",
                size_bytes=184_320,
                uploaded_at=joined,
            )
            for filename in proofs
        ]
        invites.append(
            AlumniInvite(
                email=email, full_name=name, graduation_year=grad_year, user=user, used_at=joined, created_at=at(120)
            )
        )
        mentors[key] = user
        users.append(user)

    invites += [
        AlumniInvite(email=email, full_name=name, graduation_year=year, created_at=at(120))
        for email, name, year in UNUSED_INVITES
    ]

    admin_actions = [
        AdminAction(
            admin=admin,
            target_user=mentees["yash"],
            action=AdminActionType.REJECT,
            reason=RejectionReason.INVALID_PROOF,
            feedback="The student ID image is unreadable. Please update your profile and upload a clearer scan.",
            created_at=at(5),
        ),
        AdminAction(
            admin=admin,
            target_user=mentees["mohit"],
            action=AdminActionType.RESTRICT,
            reason=RejectionReason.OTHER,
            feedback="Your account is restricted after repeated missed sessions. Contact the programme office.",
            created_at=at(10),
        ),
    ]

    mentorships: dict[str, Mentorship] = {}

    def pair(key: str, mentee: str, mentor: str, status: MentorshipStatus, days: int, message: str | None = None):
        mentorship = Mentorship(
            mentee=mentees[mentee].mentee_profile,
            mentor=mentors[mentor].mentor_profile,
            status=status,
            message=message,
            requested_at=at(days + 1),
        )
        if status == MentorshipStatus.ACTIVE:
            mentorship.responded_at = mentorship.started_at = at(days)
        mentorships[key] = mentorship

    ACTIVE, REQUESTED = MentorshipStatus.ACTIVE, MentorshipStatus.REQUESTED
    pair("priya", "priya", "rahul", ACTIVE, 24)
    pair("arjun", "arjun", "anil", ACTIVE, 30)
    pair("karan", "karan", "kavya", ACTIVE, 45)
    pair("isha", "isha", "vikram", ACTIVE, 25)
    pair("aman", "aman", "sneha", ACTIVE, 20)
    pair("tanvi-meera", "tanvi", "meera", REQUESTED, 1,
         "I want to land an ML internship and need a roadmap for deep learning projects.")
    pair("tanvi-divya", "tanvi", "divya", REQUESTED, 0,
         "Looking for feedback on my first ML web app and how to present it.")

    sessions: list[MentorshipSession] = []

    def session(mentorship: str, topic: str, when: datetime, feedback=None, log=None) -> None:
        item = MentorshipSession(
            mentorship=mentorships[mentorship],
            topic=topic,
            scheduled_at=when,
            duration_mins=60,
            meeting_link=MEETING_LINK,
            status=SessionStatus.COMPLETED if when < now else SessionStatus.SCHEDULED,
            created_at=min(when - timedelta(days=3), now),
        )
        if feedback:
            sentiment, comment = feedback
            item.feedback = SessionFeedback(sentiment=sentiment, comment=comment, submitted_at=when + timedelta(hours=1))
        if log:
            number, category, notes = log
            item.log = SessionLog(
                meeting_number=number, category=category, notes=notes, submitted_at=when + timedelta(hours=1)
            )
        sessions.append(item)

    POS, NEU, NEG = Sentiment.POSITIVE, Sentiment.NEUTRAL, Sentiment.NEGATIVE
    LOG_POS, LOG_ATTN, LOG_PROG = MentorLogCategory.POSITIVE, MentorLogCategory.NEEDS_ATTENTION, MentorLogCategory.PROGRESS
    session("priya", "Intro call", at(17, 18), (POS, "Very clear plan, loved the resources."),
            (1, LOG_POS, "For next session be prepared with examples."))
    session("priya", "Career chat", at(11, 18), (NEU, "Useful, but felt a bit rushed."))
    session("priya", "DSA roadmap", at(4, 18), log=(3, LOG_PROG, "Install all requirements before the sessions."))
    session("priya", "Mock interview", at(-2, 18))
    session("priya", "Resume review", at(-6, 20))
    session("arjun", "Research directions", at(26, 17), (POS, "Great overview of the field."),
            (1, LOG_POS, "Shortlist three labs for next time."))
    session("arjun", "Paper reading", at(19, 17), (NEG, "We could not cover much; connection kept dropping."),
            (2, LOG_ATTN, "Agreed to reschedule. Limited progress this time."))
    session("karan", "PM case practice", at(33, 19), (POS, "Exactly what I needed before the interview."),
            (1, LOG_POS, "Strong structure; work on metrics."))
    session("karan", "Offer discussion", at(8, 19), (POS, "Very helpful for negotiating my offer."),
            (2, LOG_POS, "All goals met. Ready to close."))
    session("isha", "SOP review", at(14, 20), log=(1, LOG_PROG, "First draft reviewed."))
    session("aman", "Project scoping", at(40, 20))
    session("aman", "Portfolio review", at(2, 20))

    def stalled(mentee: str, days: int, topic: str, reason: str, message: str) -> Escalation:
        return Escalation(
            type=EscalationType.STALLED,
            mentee=mentees[mentee].mentee_profile,
            author=mentees[mentee],
            requested_topic=topic,
            reason=reason,
            message=message,
            status=EscalationStatus.OPEN,
            created_at=at(days),
        )

    escalations = [
        stalled("neel", 3, "Product design", "No matching mentor",
                "I want guidance on moving from programming into product design roles."),
        stalled("dev", 2, "PhD in Economics", "Mentors at capacity",
                "I want to prepare for a PhD in Economics and need guidance on applications."),
        stalled("ritika", 1, "Communication skills", "Requested mentor declined",
                "I want to improve my communication skills for client-facing roles."),
    ]

    notifications = [
        Notification(user=mentees["priya"], message='Rahul Verma scheduled "Mock interview".',
                     link="/mentee/sessions", created_at=at(1)),
        Notification(user=mentors["meera"], message="Tanvi Gupta requested you as a mentor.",
                     link="/mentor/dashboard", created_at=at(1)),
        Notification(user=admin, message="3 mentees need a mentor assigned manually.",
                     link="/admin/escalations", created_at=at(1)),
    ]

    return DemoData(
        users=users,
        invites=invites,
        mentorships=list(mentorships.values()),
        sessions=sessions,
        escalations=escalations,
        admin_actions=admin_actions,
        notifications=notifications,
    )
