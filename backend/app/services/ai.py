import json
import uuid
from datetime import timedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from app.core.errors import AppError
from app.models import (Escalation,MenteeProfile,MentorProfile,Mentorship,MentorshipSession,SessionFeedback,SessionLog,User,Message,)
from app.models.common import utcnow
from app.models.enums import (AccountStatus,EscalationStatus,EscalationType,MentorshipStatus,SessionStatus,)
from app.schemas.ai import (AgendaIn,AgendaOut,CaseBriefOut,ChatAssistantIn,ChatAssistantOut,DraftRequestIn,DraftRequestOut,InsightsOut,MentorRankingOut,MentorRecommendationOut,MentorRecommendationsOut,SessionLogDraftOut,SessionPrepOut,SmartRepliesOut,)
from app.services import chat
from app.services.ai_service import generate_structured_json
from app.services.matching import active_counts

PLATFORM_RULES = """
You are the support assistant for the IITM BS Student Mentoring and Career Support Platform and will help user guide in platform usage.
Answer user questions strictly based on the following platform rules and user role:

- **Account Verification & Statuses:**
  - All accounts require administrator verification (`UNDER_REVIEW` -> `VERIFIED`) before full platform access.
  - Accounts still under review can only update their profile.
  - `REJECTED` accounts receive admin feedback, update profile accordingly, and resubmit for review.
  - `RESTRICTED` accounts cannot log in and need to contact administrator for access.
  - Email, roll number, and graduation year cannot be changed after registration.

- **Matching & Mentorship Limits:**
  - Mentees can have only **one mentor** at a time.
  - Verified mentees can browse available mentors form mentor section in left panel or ask admin for mentors (request message max 200 characters).
  - Verified mentors can accept **only one** mentee requests on their dashboard. 
  - Mentors review incoming requests and can accept or decline them. Accepting activates the mentorship and automatically closes the mentee's other open requests.
  - Mentees who select "Other" as their primary guidance need are automatically routed to the administrator manual-matching queue upon approval.
  - Unmatched mentees with no open requests can use "Ask Admin" to request manual pairing.

- **Extra Capacity (Mentors):**
  - Under development contact adminstrator for information.

- **Contact Details & In-App Chat:**
  - Contact details (email, mentor's profile/LinkedIn link, mentee's roll number) and in-app chat unlock **only** when a mentorship status is `ACTIVE`.
  - Chat messages are limited to 1,000 characters and become read-only once a mentorship ends.

- **Sessions & Qualitative Feedback:**
  - Mentors can create sessions by navigating to session page from left panel and clicking "Create Session".
  - Mentors schedule future mentoring sessions (topic, date/time, meeting link, agenda) and log completed meetings with a meeting count, category (Positive, Needs Attention, Progress), and written notes.
  - Mentees can submit one feedback entry per session (Positive, Neutral, or Negative sentiment + written comment) after the session takes place.
  - Feedback is strictly qualitative.

- **Ending a Mentorship & Escalations:**
  - Either party can request to end an active mentorship by selecting a reason (Goals Completed, Scope Mismatch, Inactive Communication, or Mentor Unavailable) and submitting exit feedback.
  - The initiator can withdraw an end request while it is still `PENDING`.
  - A mentee's end request gives the mentor a **5-day confirmation window**; if unanswered after 5 days, it automatically escalates to administrators.
  - The other party can **Confirm** (ending the mentorship with their feedback) or **Dispute** (escalating to admins as a `CONFLICT`; the mentorship remains active until an admin decides).
  - Administrators manually review `STALLED` (unmatched mentee) and `CONFLICT` (disputed/expired closure) escalations.

- **Security:**
  - Changing your password immediately logs out all existing sessions.

Guidelines:
- Keep answers concise, clear, role based and helpful.
- Tailor explanations to the user's role (Mentee, Mentor, or Admin) when known.
- Never invent features, policies, or numeric ratings that are not listed above.
- If a user asks about account-specific issues or edge cases outside these rules, advise them to contact a programme administrator.
""".strip()

def _prompt(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)

def _mentee(session: Session, user: User) -> MenteeProfile:
    profile = session.get(MenteeProfile, user.id)
    if profile is None:
        raise AppError(404, "NOT_FOUND", "Mentee profile not found.")
    return profile

def _mentor(session: Session, user: User) -> MentorProfile:
    profile = session.get(MentorProfile, user.id)
    if profile is None:
        raise AppError(404, "NOT_FOUND", "Mentor profile not found.")
    return profile

def _own_session(session: Session, session_id: uuid.UUID, user: User, side: str) -> MentorshipSession:
    item = session.get(MentorshipSession, session_id)
    if item is None or getattr(item.mentorship, side) != user.id:
        raise AppError(404, "NOT_FOUND", "Session not found.")
    return item

def _own_mentorship(session: Session, mentorship_id: uuid.UUID, user: User) -> Mentorship:
    item = session.get(Mentorship, mentorship_id)
    if item is None or item.mentor_id != user.id:
        raise AppError(404, "NOT_FOUND", "Mentorship not found.")
    return item

def _recent_logs(session: Session, mentorship_id: uuid.UUID, limit: int) -> list[SessionLog]:
    return list(
        session.scalars(
            select(SessionLog)
            .join(MentorshipSession)
            .where(MentorshipSession.mentorship_id == mentorship_id)
            .order_by(SessionLog.submitted_at.desc())
            .limit(limit)
        )
    )

async def chat_assistant(session: Session, user: User, body: ChatAssistantIn) -> ChatAssistantOut:
    system = (
        f"{PLATFORM_RULES}. The current user role is {user.role.value} and account status is {user.status.value}. Answer briefly, safely, and do not invent platform capabilities."
    )
    history = [{"role": item.role, "content": item.content} for item in body.history]
    history.append({"role": "user", "content": body.message})
    return await generate_structured_json(system, _prompt(history), ChatAssistantOut)

async def draft_request(session: Session, user: User, body: DraftRequestIn) -> DraftRequestOut:
    mentee = _mentee(session, user)
    mentor = session.get(MentorProfile, body.mentor_id)
    if mentor is None or mentor.user.status != AccountStatus.VERIFIED:
        raise AppError(404, "NOT_FOUND", "Mentor not found.")

    data = {
        "mentee": {
            "needs": [need.category.name for need in mentee.needs],
            "interests": [tag.name for tag in mentee.interests],
            "academic_level": mentee.academic_level.value,
            "about": (mentee.about or "").strip(),
        },
        "mentor": {
            "domains": [domain.name for domain in mentor.domains],
            "current_role": mentor.current_position,
            "about": mentor.about,
        },
    }
    result = await generate_structured_json(
        "Write a concise mentorship request intro and 2-3 specific match reasons as a mentee. Do not promise outcomes or use contact details. Keep the intro at most 200 characters.",
        _prompt(data),
        DraftRequestOut,
    )
    result.draft_message = result.draft_message.strip()[:200]
    return result

async def session_prep(session: Session, user: User, session_id: uuid.UUID) -> SessionPrepOut:
    item = _own_session(session, session_id, user, "mentee_id")
    if item.status != SessionStatus.SCHEDULED:
        raise AppError(409, "SESSION_NOT_SCHEDULED", "Session preparation is available only for scheduled sessions.")
    logs = _recent_logs(session, item.mentorship_id, 2)
    data = {
        "session": {"topic": item.topic, "agenda": item.agenda},
        "previous_mentor_notes": [log.notes for log in logs],
    }
    return await generate_structured_json(
        "Generate 2-4 focused questions and a short preparation checklist for a mentee's upcoming session.",
        _prompt(data),
        SessionPrepOut,
    )

async def draft_agenda(session: Session, user: User, body: AgendaIn) -> AgendaOut:
    mentorship = _own_mentorship(session, body.mentorship_id, user)
    if mentorship.status != MentorshipStatus.ACTIVE:
        raise AppError(409, "MENTORSHIP_NOT_ACTIVE", "A session agenda can only be generated for an active mentorship.")
    mentee = session.get(MenteeProfile, mentorship.mentee_id)
    if mentee is None:
        raise AppError(404, "NOT_FOUND", "Mentee profile not found.")
    logs = _recent_logs(session, mentorship.id, 5)
    data = {
        "topic": body.topic,
        "mentee": {
            "needs": [need.category.name for need in mentee.needs],
            "academic_level": mentee.academic_level.value,
        },
        "previous_session_notes": [log.notes for log in logs],
    }
    result = await generate_structured_json(
        "Create a structured, time-boxed agenda of at most 200 characters. Use the topic and prior notes; do not invent facts.",
        _prompt(data),
        AgendaOut,
    )
    result.agenda = result.agenda.strip()[:200]
    return result

async def draft_session_log(session: Session, user: User, session_id: uuid.UUID) -> SessionLogDraftOut:
    item = _own_session(session, session_id, user, "mentor_id")
    # if item.status != SessionStatus.COMPLETED:
    #     raise AppError(409, "SESSION_NOT_COMPLETED", "A session log draft is available only for completed sessions.")
    previous = session.scalar(
        select(MentorshipSession)
        .where(MentorshipSession.mentorship_id == item.mentorship_id, MentorshipSession.scheduled_at < item.scheduled_at)
        .order_by(MentorshipSession.scheduled_at.desc())
        .limit(1)
    )
    message_query = select(Message).where(
        Message.mentorship_id == item.mentorship_id,
        Message.created_at <= item.scheduled_at,
    )
    if previous is not None:
        message_query = message_query.where(Message.created_at >= previous.scheduled_at)
    messages = list(session.scalars(message_query.order_by(Message.created_at.desc()).limit(20)).all())
    messages.reverse()
    data = {
        "session": {"topic": item.topic, "agenda": item.agenda},
        "messages": [
            {"role": "mentor" if message.sender_id == user.id else "mentee", "content": message.body}
            for message in messages
        ],
    }
    result = await generate_structured_json(
        "Suggest key focus points for mentee based on topic and agenda of current session as mentor. Do not invented details and keep it under 500 characters.",
        _prompt(data),
        SessionLogDraftOut,
    )
    result.draft_notes = result.draft_notes.strip()[:500]
    return result

async def smart_replies(session: Session, user: User, mentorship_id: uuid.UUID) -> SmartRepliesOut:
    mentorship = _own_mentorship(session, mentorship_id, user)
    if mentorship.status != MentorshipStatus.ACTIVE:
        raise AppError(409, "MENTORSHIP_NOT_ACTIVE", "Smart replies are available only for active mentorships.")
    messages = chat.messages(session, user, mentorship_id, None)[-5:]
    data = [
        {"role": "mentor" if message.sender_id == user.id else "mentee", "content": message.text}
        for message in messages
    ]
    return await generate_structured_json(
        "Return exactly 2 short, helpful reply as an instructor",
        _prompt(data),
        SmartRepliesOut,
    )

async def escalation_brief(session: Session, escalation_id: uuid.UUID) -> CaseBriefOut:
    escalation = session.get(Escalation, escalation_id)
    if escalation is None:
        raise AppError(404, "NOT_FOUND", "Escalation not found.")
    completed = session.scalar(
        select(func.count())
        .select_from(MentorshipSession)
        .where(
            MentorshipSession.mentorship_id == escalation.mentorship_id,
            MentorshipSession.status == SessionStatus.COMPLETED,
        )
    ) or 0
    end_request = escalation.end_request
    data = {
        "type": escalation.type.value,
        "requested_topic": escalation.requested_topic,
        "reason": escalation.reason,
        "message": escalation.message,
        "completed_sessions": completed,
        "end_request": (
            {
                "reason": end_request.reason.value,
                "exit_feedback": end_request.exit_feedback,
                "response_feedback": end_request.response_feedback,
                "status": end_request.status.value,
            }
            if end_request
            else None
        ),
    }
    return await generate_structured_json(
        "Create a neutral 3-bullet case brief comparing both sides. Recommend RESOLVE, REJECT, or MEDIATE and explain the rationale.",
        _prompt(data),
        CaseBriefOut,
    )

async def recommend_mentors(session: Session, escalation_id: uuid.UUID) -> MentorRecommendationsOut:
    escalation = session.get(Escalation, escalation_id)
    if escalation is None:
        raise AppError(404, "NOT_FOUND", "Escalation not found.")
    if escalation.type != EscalationType.STALLED or escalation.status != EscalationStatus.OPEN:
        raise AppError(409, "NOT_STALLED", "This escalation is not an open stalled request.")

    mentors = session.scalars(
        select(MentorProfile)
        .join(MentorProfile.user)
        .where(User.status == AccountStatus.VERIFIED)
        .options(
            selectinload(MentorProfile.user),
            selectinload(MentorProfile.domains),
            selectinload(MentorProfile.tags),
        )
    ).all()
    counts = active_counts(session, [mentor.user_id for mentor in mentors])
    available = [mentor for mentor in mentors if counts.get(mentor.user_id, 0) < mentor.capacity]
    if not available:
        return MentorRecommendationsOut(recommendations=[])

    candidates = {
        mentor.user_id: {
            "mentor_id": str(mentor.user_id),
            "full_name": mentor.user.full_name,
            "current_role": mentor.current_position,
            "domains": [domain.name for domain in mentor.domains],
            "tags": [tag.name for tag in mentor.tags],
            "about": mentor.about,
        }
        for mentor in available
    }
    data = {
        "mentee": {
            "requested_topic": escalation.requested_topic,
            "request_message": escalation.message,
        },
        "candidates": list(candidates.values()),
    }
    ranking = await generate_structured_json(
        "Rank up to 3 mentors for an administrator reviewing this mentee's request. "
        "Write the match explanations for the administrator, not the mentee. "
        "Return only mentor IDs from the candidates.",
        _prompt(data),
        MentorRankingOut,
    )
    recommendations = []
    for item in ranking.recommendations:
        candidate = candidates.get(item.mentor_id)
        if candidate:
            recommendations.append(
                MentorRecommendationOut(
                    mentor_id=item.mentor_id,
                    full_name=candidate["full_name"],
                    match_reason=item.match_reason,
                )
            )
    return MentorRecommendationsOut(recommendations=recommendations)

async def insights(session: Session) -> InsightsOut:
    cutoff = utcnow() - timedelta(days=30)
    feedback = session.execute(
        select(MentorshipSession.topic, SessionFeedback.comment, SessionFeedback.sentiment)
        .join(SessionFeedback, SessionFeedback.session_id == MentorshipSession.id)
        .where(SessionFeedback.submitted_at >= cutoff)
    ).all()
    logs = session.execute(
        select(MentorshipSession.topic, SessionLog.notes, SessionLog.category)
        .join(SessionLog, SessionLog.session_id == MentorshipSession.id)
        .where(SessionLog.submitted_at >= cutoff)
    ).all()
    escalations = session.scalars(
        select(Escalation).where(
            Escalation.status == EscalationStatus.OPEN,
            Escalation.created_at >= cutoff,
        )
    ).all()
    data = {
        "session_feedback": [
            {"topic": row.topic, "sentiment": row.sentiment.value, "comment": row.comment} for row in feedback
        ],
        "mentor_logs": [
            {"topic": row.topic, "category": row.category.value, "notes": row.notes} for row in logs
        ],
        "open_escalations": [
            {
                "type": item.type.value,
                "requested_topic": item.requested_topic,
                "reason": item.reason,
                "message": item.message,
            }
            for item in escalations
        ],
    }
    return await generate_structured_json(
        "Create a concise executive programme health digest. Return highlights, top topics, and risk flags based only on the supplied recent data.",
        _prompt(data),
        InsightsOut,
    )