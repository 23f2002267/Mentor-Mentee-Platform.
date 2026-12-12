import { api } from '@/api/client'

export const aiApi = {
  chatAssistant: (message, history = []) => api.post('/ai/chat-assistant', { message, history }),
  draftRequest: (mentor_id) => api.post('/ai/mentee/draft-request', { mentor_id }),
  sessionPrep: (session_id) => api.post(`/ai/mentee/session-prep/${session_id}`),
  draftAgenda: (mentorship_id, topic) => api.post('/ai/mentor/draft-agenda', { mentorship_id, topic }),
  draftSessionLog: (session_id) => api.post(`/ai/mentor/draft-session-log/${session_id}`),
  smartReplies: (mentorship_id) => api.post(`/ai/mentor/smart-replies/${mentorship_id}`),
  escalationBrief: (escalation_id) => api.get(`/ai/admin/escalations/${escalation_id}/brief`),
  recommendMentors: (escalation_id) => api.get(`/ai/admin/escalations/${escalation_id}/recommend-mentors`),
  adminInsights: () => api.get('/ai/admin/insights'),
}
