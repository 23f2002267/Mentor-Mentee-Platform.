import uuid
from fastapi import APIRouter
from app.api.deps import AdminUser, CurrentUser, Db, VerifiedMentee, VerifiedMentor
from app.api.openapi import errors
from app.core.rate_limit import check_ai_limit
from app.schemas.ai import (AgendaIn,AgendaOut,ChatAssistantIn,ChatAssistantOut,DraftRequestIn,DraftRequestOut,CaseBriefOut,InsightsOut,MentorRecommendationsOut,SessionLogDraftOut,SessionPrepOut,SmartRepliesOut,)
from app.schemas.common import ErrorOut
from app.services import ai

router = APIRouter(prefix="/ai")

AI_RESPONSES = {
    429: {"model": ErrorOut},
    503: {"model": ErrorOut},
}
@router.post("/chat-assistant",response_model=ChatAssistantOut,tags=["AI: Assistant"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503),)
async def chat_assistant(body: ChatAssistantIn, user: CurrentUser, db: Db) -> ChatAssistantOut:
    check_ai_limit("ai", 20, 60, user)
    return await ai.chat_assistant(db, user, body)

@router.post("/mentee/draft-request",response_model=DraftRequestOut,tags=["AI: Mentee"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_FOUND=404),)
async def draft_request(body: DraftRequestIn, mentee: VerifiedMentee, db: Db) -> DraftRequestOut:
    check_ai_limit("ai", 20, 60, mentee)
    return await ai.draft_request(db, mentee, body)

@router.post("/mentee/session-prep/{session_id}",response_model=SessionPrepOut,tags=["AI: Mentee"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_FOUND=404),)
async def session_prep(session_id: uuid.UUID, mentee: VerifiedMentee, db: Db) -> SessionPrepOut:
    check_ai_limit("ai", 20, 60, mentee)
    return await ai.session_prep(db, mentee, session_id)

@router.post("/mentor/draft-agenda",response_model=AgendaOut,tags=["AI: Mentor"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_FOUND=404, MENTORSHIP_NOT_ACTIVE=409),)
async def draft_agenda(body: AgendaIn, mentor: VerifiedMentor, db: Db) -> AgendaOut:
    check_ai_limit("ai", 20, 60, mentor)
    return await ai.draft_agenda(db, mentor, body)

@router.post("/mentor/draft-session-log/{session_id}",response_model=SessionLogDraftOut,tags=["AI: Mentor"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_FOUND=404),)
async def draft_session_log(session_id: uuid.UUID, mentor: VerifiedMentor, db: Db) -> SessionLogDraftOut:
    check_ai_limit("ai", 20, 60, mentor)
    return await ai.draft_session_log(db, mentor, session_id)

@router.post("/mentor/smart-replies/{mentorship_id}",response_model=SmartRepliesOut,tags=["AI: Mentor"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_FOUND=404, MENTORSHIP_NOT_ACTIVE=409),)
async def smart_replies(mentorship_id: uuid.UUID, mentor: VerifiedMentor, db: Db) -> SmartRepliesOut:
    check_ai_limit("ai", 20, 60, mentor)
    return await ai.smart_replies(db, mentor, mentorship_id)


@router.get("/admin/escalations/{escalation_id}/brief",response_model=CaseBriefOut,tags=["AI: Admin"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_FOUND=404),)
async def escalation_brief(escalation_id: uuid.UUID, admin: AdminUser, db: Db) -> CaseBriefOut:
    check_ai_limit("ai", 20, 60, admin)
    return await ai.escalation_brief(db, escalation_id)


@router.get("/admin/escalations/{escalation_id}/recommend-mentors",response_model=MentorRecommendationsOut,tags=["AI: Admin"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503, NOT_STALLED=409),)
async def recommend_mentors(escalation_id: uuid.UUID, admin: AdminUser, db: Db) -> MentorRecommendationsOut:
    check_ai_limit("ai", 20, 60, admin)
    return await ai.recommend_mentors(db, escalation_id)

@router.get("/admin/insights",response_model=InsightsOut,tags=["AI: Admin"],responses=AI_RESPONSES,openapi_extra=errors(AI_SERVICE_UNAVAILABLE=503),)
async def insights(admin: AdminUser, db: Db) -> InsightsOut:
    check_ai_limit("ai", 20, 60, admin)
    return await ai.insights(db)