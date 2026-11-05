// Enum values mirror the ER / class diagrams so the backend can reuse them as-is.

export const Role = { MENTEE: 'MENTEE', MENTOR: 'MENTOR', ADMIN: 'ADMIN' }

export const AccountStatus = {
  PENDING_OTP: 'PENDING_OTP',
  UNDER_REVIEW: 'UNDER_REVIEW',
  VERIFIED: 'VERIFIED',
  REJECTED: 'REJECTED',
  RESTRICTED: 'RESTRICTED',
}

export const AcademicLevel = {
  DIPLOMA: 'Diploma (Programming/Data Science)',
  BSC_DEGREE: 'BSc Degree',
  BS_DEGREE: 'BS Degree',
}

export const PrimaryCategory = {
  JOB_CAREER: 'Job / Career Guidance',
  SKILL_ACQUISITION: 'Skill Acquisition',
  COURSE_ACADEMIC_PREP: 'Course / Academic Prep',
  OTHER: 'Other',
}

// guidance_categories: secondary options for each primary category.
export const SecondaryCategories = {
  JOB_CAREER: ['Tech / AI', 'Data Engineering', 'Product', 'Higher Studies / Masters', 'Interview Prep'],
  SKILL_ACQUISITION: ['Deep Learning', 'Cloud / DevOps', 'Full-Stack Web', 'System Design'],
  COURSE_ACADEMIC_PREP: ['Math / Stats Foundations', 'Machine Learning Practice', 'Electives'],
}

export const MentorDomainGroups = [
  { key: 'JOB_CAREER', label: 'Job / Career' },
  { key: 'SKILL_ACQUISITION', label: 'Skill Acquisition' },
  { key: 'COURSE_ACADEMIC_PREP', label: 'Course / Academic Prep' },
]

// Vocabulary behind the "Find a mentor" filter chips.
export const MentorTags = {
  jobs: ['Software', 'Data science', 'Product', 'Core / Other'],
  skills: ['Programming', 'Communication', 'Interviews'],
  study: ['Masters', 'PhD'],
}
export const AllMentorTags = [...MentorTags.jobs, ...MentorTags.skills, ...MentorTags.study]

// How a domain ticked at mentor sign-up maps onto the filter chips.
export const DomainToTags = {
  'Tech / AI': ['Software'],
  'Data Engineering': ['Data science'],
  Product: ['Product'],
  'Higher Studies / Masters': ['Masters'],
  'Interview Prep': ['Interviews'],
  'Deep Learning': ['Data science', 'Programming'],
  'Cloud / DevOps': ['Software', 'Programming'],
  'Full-Stack Web': ['Software', 'Programming'],
  'System Design': ['Software', 'Programming'],
  'Math / Stats Foundations': ['Data science'],
  'Machine Learning Practice': ['Data science', 'Programming'],
  Electives: ['Core / Other'],
}

export const Industries = ['Software', 'Data Science', 'Finance', 'Product', 'Design', 'Research', 'Core Engineering', 'Other']

export const MentorshipStatus = {
  REQUESTED: 'REQUESTED',
  ACTIVE: 'ACTIVE',
  DECLINED: 'DECLINED',
  WITHDRAWN: 'WITHDRAWN',
  ENDED: 'ENDED',
}

export const SessionStatus = { SCHEDULED: 'SCHEDULED', COMPLETED: 'COMPLETED' }

export const Sentiment = { POSITIVE: 'Positive', NEUTRAL: 'Neutral', NEGATIVE: 'Negative' }

export const MentorLogCategory = {
  POSITIVE: { label: 'Positive', hint: 'Constructive direction & milestones met' },
  NEEDS_ATTENTION: { label: 'Needs Attention / Negative', hint: 'Communication lag or scope mismatch' },
  PROGRESS: { label: 'Overall Progress Tracking', hint: 'Routine milestone check-in' },
}

export const EndReason = {
  GOALS_COMPLETED: 'Goals Successfully Completed',
  SCOPE_MISMATCH: 'Irreconcilable Scope Mismatch',
  INACTIVE_COMMUNICATION: 'Inactive Communication',
  MENTOR_UNAVAILABLE: 'Mentor Unavailable',
}

export const EndRequestStatus = {
  PENDING: 'PENDING',
  CONFIRMED: 'CONFIRMED',
  WITHDRAWN: 'WITHDRAWN',
  DISPUTED: 'DISPUTED',
  AUTO_ESCALATED: 'AUTO_ESCALATED',
}

export const EscalationType = { STALLED: 'STALLED', CONFLICT: 'CONFLICT' }
export const EscalationStatus = { OPEN: 'OPEN', RESOLVED: 'RESOLVED', REJECTED: 'REJECTED' }

export const RejectReasons = ['Invalid proof', 'Incomplete details', 'Other']

export const END_CONFIRM_DAYS = 5
export const MESSAGE_LIMIT = 200
export const REQUIREMENT_LIMIT = 500
export const MAX_DOCUMENT_BYTES = 5 * 1024 * 1024
