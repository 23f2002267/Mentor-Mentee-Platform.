// Dummy data, shaped after the ER diagram. Dates are relative to "now" so the demo never looks stale.
// To connect the backend, replace the store actions in stores/platform.js with API calls and drop this file.

const DAY = 86400000
const ago = (days, hour = 10) => {
  const d = new Date(Date.now() - days * DAY)
  d.setHours(hour, 0, 0, 0)
  return d.toISOString()
}
const ahead = (days, hour = 18) => ago(-days, hour)

const mentee = (id, full_name, roll, level, status, days, profile = {}) => ({
  id,
  full_name,
  email: `${roll}@ds.study.iitm.ac.in`,
  role: 'MENTEE',
  status,
  created_at: ago(days),
  review_feedback: null,
  photo: null,
  profile: {
    roll_number: roll,
    academic_level: level,
    other_description: '',
    needs: [
      { primary: 'JOB_CAREER', name: 'Interview Prep', is_primary: true },
    ],
    interests: ['Software', 'Programming'],
    about: '',
    document: 'student_id_card.pdf',
    ...profile,
  },
})

const mentor = (id, full_name, email, status, days, profile) => ({
  id,
  full_name,
  email,
  role: 'MENTOR',
  status,
  created_at: ago(days),
  review_feedback: null,
  photo: null,
  profile: {
    graduation_year: 2022,
    current_role: '',
    industry: 'Software',
    profile_url: '',
    years_experience: 3,
    capacity: 1,
    domains: [],
    tags: [],
    about: '',
    availability: 'Weekday evenings',
    proofs: [],
    capacity_prompt: false,
    ...profile,
  },
})

const jobNeed = (name) => ({ primary: 'JOB_CAREER', name, is_primary: false })
const skillNeed = (name) => ({ primary: 'SKILL_ACQUISITION', name, is_primary: false })
const courseNeed = (name) => ({ primary: 'COURSE_ACADEMIC_PREP', name, is_primary: false })
const needs = (...list) => list.map((n, i) => ({ ...n, is_primary: i === 0 }))

export function createSeed() {
  const users = [
    {
      id: 'admin-1',
      full_name: 'Programme Admin',
      email: 'admin@study.iitm.ac.in',
      role: 'ADMIN',
      status: 'VERIFIED',
      created_at: ago(120),
      review_feedback: null,
      photo: null,
      profile: {},
    },

    // --- Verified mentees ---
    mentee('me-priya', 'Priya Sharma', '21f1000123', 'BSC_DEGREE', 'VERIFIED', 50, {
      needs: needs(jobNeed('Tech / AI'), jobNeed('Interview Prep')),
      interests: ['Software', 'Programming'],
      about: 'Aspiring backend developer, interested in internships and open source.',
    }),
    mentee('me-arjun', 'Arjun Mehta', '21f1000245', 'BS_DEGREE', 'VERIFIED', 44, {
      needs: needs(skillNeed('Deep Learning')),
      interests: ['Data science', 'PhD'],
    }),
    mentee('me-tanvi', 'Tanvi Gupta', '22f1000311', 'DIPLOMA', 'VERIFIED', 12, {
      needs: needs(skillNeed('Deep Learning'), courseNeed('Machine Learning Practice')),
      interests: ['Data science', 'Programming'],
      about: 'Diploma student working towards an ML internship.',
    }),
    mentee('me-karan', 'Karan Patel', '20f1000402', 'BS_DEGREE', 'VERIFIED', 58, {
      needs: needs(jobNeed('Product')),
      interests: ['Product', 'Communication'],
    }),
    mentee('me-isha', 'Isha Verma', '21f1000518', 'BSC_DEGREE', 'VERIFIED', 38, {
      needs: needs(jobNeed('Higher Studies / Masters')),
      interests: ['Masters'],
    }),
    mentee('me-aman', 'Aman Gupta', '22f1000677', 'BSC_DEGREE', 'VERIFIED', 31, {
      needs: needs(skillNeed('Full-Stack Web')),
      interests: ['Software', 'Programming'],
    }),
    mentee('me-dev', 'Dev Malhotra', '22f1000733', 'BS_DEGREE', 'VERIFIED', 26, {
      needs: needs({ primary: 'OTHER', name: 'Other', is_primary: true }),
      other_description: 'I want to prepare for a PhD in Economics and need guidance on applications.',
      interests: ['PhD'],
    }),
    mentee('me-ritika', 'Ritika Sen', '23f1000156', 'BSC_DEGREE', 'VERIFIED', 21, {
      needs: needs({ primary: 'OTHER', name: 'Other', is_primary: true }),
      other_description: 'I want to improve my communication skills for client-facing roles.',
      interests: ['Communication'],
    }),
    mentee('me-neel', 'Neel Desai', '23f1000289', 'DIPLOMA', 'VERIFIED', 17, {
      needs: needs({ primary: 'OTHER', name: 'Other', is_primary: true }),
      other_description: 'I want guidance on moving from programming into product design roles.',
      interests: ['Product', 'Communication'],
    }),
    mentee('me-mohit', 'Mohit Jain', '22f1000890', 'BSC_DEGREE', 'RESTRICTED', 47, {
      needs: needs(jobNeed('Data Engineering')),
      interests: ['Data science'],
    }),

    // --- Registrations waiting for an admin ---
    mentee('me-aditi', 'Aditi Nair', '24f1000111', 'BSC_DEGREE', 'UNDER_REVIEW', 2, {
      needs: needs(jobNeed('Interview Prep'), jobNeed('Tech / AI')),
      interests: ['Software', 'Interviews'],
    }),
    mentee('me-nitin', 'Nitin Rao', '24f1000222', 'DIPLOMA', 'UNDER_REVIEW', 1, {
      needs: needs(courseNeed('Math / Stats Foundations')),
      interests: ['Data science'],
    }),
    mentee('me-farah', 'Farah Ali', '24f1000333', 'BS_DEGREE', 'UNDER_REVIEW', 3, {
      needs: needs(skillNeed('System Design')),
      interests: ['Software'],
    }),
    mentee('me-kabir', 'Kabir Shah', '24f1000444', 'BSC_DEGREE', 'UNDER_REVIEW', 0, {
      needs: needs(jobNeed('Product')),
      interests: ['Product'],
    }),
    mentee('me-yash', 'Yash Malik', '24f1000555', 'DIPLOMA', 'REJECTED', 6, {
      needs: needs(jobNeed('Data Engineering')),
      interests: ['Data science'],
    }),

    // --- Verified mentors ---
    mentor('mt-rahul', 'Rahul Verma', 'rahul.v@alumni.iitm.ac.in', 'VERIFIED', 70, {
      graduation_year: 2023, current_role: 'Data Scientist, Acme', industry: 'Data Science',
      profile_url: 'linkedin.com/in/rahulv', years_experience: 6,
      domains: ['Tech / AI', 'Higher Studies / Masters', 'Interview Prep', 'Deep Learning', 'Machine Learning Practice'],
      tags: ['Data science', 'Software', 'Programming', 'Interviews'],
      about: 'Backend engineer working on payments, now in data science. Happy to help with DSA prep, internships and first-job decisions.',
      proofs: ['linkedin.com/in/rahulv', 'alumni_id.pdf'],
      capacity_prompt: true,
    }),
    mentor('mt-sneha', 'Sneha Iyer', 'sneha.i@alumni.iitm.ac.in', 'VERIFIED', 66, {
      graduation_year: 2022, current_role: 'SDE II, Globex', years_experience: 4,
      profile_url: 'linkedin.com/in/snehaiyer',
      domains: ['Tech / AI', 'Interview Prep', 'Full-Stack Web'],
      tags: ['Software', 'Programming', 'Interviews'],
      about: 'Backend developer. I enjoy mock interviews and code reviews.',
      proofs: ['linkedin.com/in/snehaiyer', 'alumni_id.pdf'],
    }),
    mentor('mt-anil', 'Dr. Anil Rao', 'anil.r@alumni.iitm.ac.in', 'VERIFIED', 64, {
      graduation_year: 2021, current_role: 'Postdoc, ETH Zurich', industry: 'Research', years_experience: 8,
      profile_url: 'linkedin.com/in/anilrao',
      domains: ['Higher Studies / Masters', 'Deep Learning'],
      tags: ['PhD', 'Masters', 'Data science'],
      about: 'Researcher in machine learning. Glad to help with PhD applications and research direction.',
      proofs: ['linkedin.com/in/anilrao', 'degree_certificate.pdf'],
    }),
    mentor('mt-kavya', 'Kavya Nair', 'kavya.n@alumni.iitm.ac.in', 'VERIFIED', 60, {
      graduation_year: 2021, current_role: 'PM, Initech', industry: 'Product', years_experience: 5,
      profile_url: 'linkedin.com/in/kavyanair',
      domains: ['Product', 'Interview Prep'],
      tags: ['Product', 'Communication', 'Interviews'],
      about: 'Product manager who moved from engineering. Ask me about PM interviews.',
      proofs: ['linkedin.com/in/kavyanair', 'alumni_id.pdf'],
    }),
    mentor('mt-vikram', 'Vikram Singh', 'vikram.s@alumni.iitm.ac.in', 'VERIFIED', 55, {
      graduation_year: 2024, current_role: 'MS student, CMU', industry: 'Research', years_experience: 2,
      profile_url: 'linkedin.com/in/vikrams',
      domains: ['Higher Studies / Masters', 'Tech / AI'],
      tags: ['Software', 'Programming', 'Masters'],
      about: 'Currently doing my Masters abroad. Happy to talk about applications and funding.',
      proofs: ['linkedin.com/in/vikrams', 'offer_letter.pdf'],
    }),
    mentor('mt-meera', 'Meera Joshi', 'meera.j@alumni.iitm.ac.in', 'VERIFIED', 52, {
      graduation_year: 2023, current_role: 'ML Engineer, Umbrella', industry: 'Data Science', years_experience: 3,
      profile_url: 'linkedin.com/in/meerajoshi',
      domains: ['Tech / AI', 'Deep Learning', 'Machine Learning Practice'],
      tags: ['Software', 'Programming', 'Data science'],
      about: 'ML engineer working on recommendation systems. I can help you plan ML projects.',
      proofs: ['linkedin.com/in/meerajoshi', 'alumni_id.pdf'],
    }),
    mentor('mt-ishaan', 'Ishaan Kulkarni', 'ishaan.k@alumni.iitm.ac.in', 'VERIFIED', 48, {
      graduation_year: 2022, current_role: 'Data Engineer, Stark Labs', industry: 'Data Science', years_experience: 4,
      profile_url: 'linkedin.com/in/ishaank',
      domains: ['Data Engineering', 'Cloud / DevOps'],
      tags: ['Data science', 'Programming'],
      about: 'I build data pipelines. Can help with SQL, Spark and cloud basics.',
      proofs: ['linkedin.com/in/ishaank', 'alumni_id.pdf'],
    }),
    mentor('mt-pooja', 'Pooja Reddy', 'pooja.r@alumni.iitm.ac.in', 'VERIFIED', 45, {
      graduation_year: 2021, current_role: 'Engineering Manager, Hooli', years_experience: 7,
      profile_url: 'linkedin.com/in/poojareddy',
      domains: ['System Design', 'Interview Prep', 'Tech / AI'],
      tags: ['Software', 'Communication', 'Interviews'],
      about: 'Engineering manager who has interviewed hundreds of candidates.',
      proofs: ['linkedin.com/in/poojareddy', 'alumni_id.pdf'],
    }),
    mentor('mt-tarun', 'Tarun Bhatia', 'tarun.b@alumni.iitm.ac.in', 'VERIFIED', 40, {
      graduation_year: 2023, current_role: 'Analyst, Wayne Capital', industry: 'Finance', years_experience: 3,
      profile_url: 'linkedin.com/in/tarunb',
      domains: ['Math / Stats Foundations', 'Electives'],
      tags: ['Core / Other', 'Data science', 'Communication'],
      about: 'Quant analyst. I can help with statistics and choosing electives.',
      proofs: ['linkedin.com/in/tarunb', 'alumni_id.pdf'],
    }),
    mentor('mt-divya', 'Divya Menon', 'divya.m@alumni.iitm.ac.in', 'VERIFIED', 36, {
      graduation_year: 2022, current_role: 'Full-Stack Engineer, Soylent', years_experience: 4,
      profile_url: 'linkedin.com/in/divyamenon',
      domains: ['Full-Stack Web', 'Cloud / DevOps'],
      tags: ['Software', 'Programming'],
      about: 'Full-stack developer. Happy to review your projects and portfolio.',
      proofs: ['linkedin.com/in/divyamenon', 'alumni_id.pdf'],
    }),
    mentor('mt-lakshmi', 'Lakshmi Pillai', 'lakshmi.p@alumni.iitm.ac.in', 'VERIFIED', 33, {
      graduation_year: 2024, current_role: 'MS student, Georgia Tech', industry: 'Research', years_experience: 2,
      profile_url: 'linkedin.com/in/lakshmip',
      domains: ['Higher Studies / Masters', 'Machine Learning Practice'],
      tags: ['Masters', 'Data science'],
      about: 'Masters student in analytics. Ask me about SOPs and shortlisting universities.',
      proofs: ['linkedin.com/in/lakshmip', 'alumni_id.pdf'],
    }),
    mentor('mt-siddharth', 'Siddharth Rane', 'siddharth.r@alumni.iitm.ac.in', 'VERIFIED', 29, {
      graduation_year: 2021, current_role: 'Product Analyst, Vehement', industry: 'Product', years_experience: 5,
      profile_url: 'linkedin.com/in/siddharthr',
      domains: ['Product', 'Data Engineering'],
      tags: ['Product', 'Data science', 'Communication'],
      about: 'Product analyst. Can help you move from analytics to product roles.',
      proofs: ['linkedin.com/in/siddharthr', 'alumni_id.pdf'],
    }),

    // --- Mentor applications waiting for an admin ---
    mentor('mt-rohan', 'Rohan Das', 'rohan.d@alumni.iitm.ac.in', 'UNDER_REVIEW', 5, {
      graduation_year: 2020, current_role: 'Associate, Wayne Capital', industry: 'Finance', years_experience: 7,
      profile_url: 'linkedin.com/in/rohandas',
      domains: ['Math / Stats Foundations', 'Interview Prep'], tags: ['Core / Other', 'Interviews'],
      proofs: ['linkedin.com/in/rohandas', 'degree_certificate.pdf'],
    }),
    mentor('mt-aisha', 'Aisha Khan', 'aisha.k@alumni.iitm.ac.in', 'UNDER_REVIEW', 7, {
      graduation_year: 2023, current_role: 'Product Designer, Massive', industry: 'Design', years_experience: 3,
      profile_url: 'linkedin.com/in/aishakhan',
      domains: ['Product'], tags: ['Product', 'Communication'],
      proofs: ['linkedin.com/in/aishakhan'],
    }),
    mentor('mt-nikhil', 'Nikhil Rao', 'nikhil.r@alumni.iitm.ac.in', 'UNDER_REVIEW', 8, {
      graduation_year: 2021, current_role: 'Research Fellow, Cyberdyne', industry: 'Research', years_experience: 5,
      profile_url: 'linkedin.com/in/nikhilrao',
      domains: ['Higher Studies / Masters', 'Deep Learning'], tags: ['PhD', 'Data science'],
      proofs: ['linkedin.com/in/nikhilrao', 'offer_letter.pdf'],
    }),
  ]

  users.find((u) => u.id === 'me-yash').review_feedback = {
    reason: 'Invalid proof',
    feedback: 'The student ID image is unreadable. Please update your profile and upload a clearer scan.',
  }
  users.find((u) => u.id === 'me-mohit').review_feedback = {
    reason: 'Other',
    feedback: 'Your account is restricted after repeated missed sessions. Contact the programme office.',
  }

  const ship = (id, mentee_id, mentor_id, status, days, extra = {}) => ({
    id,
    mentee_id,
    mentor_id,
    assigned_by: null,
    status,
    message: '',
    requested_at: ago(days + 1),
    started_at: status === 'REQUESTED' ? null : ago(days),
    ended_at: null,
    ...extra,
  })

  const mentorships = [
    ship('ms-priya', 'me-priya', 'mt-rahul', 'ACTIVE', 24),
    ship('ms-arjun', 'me-arjun', 'mt-anil', 'ACTIVE', 30),
    ship('ms-karan', 'me-karan', 'mt-kavya', 'ACTIVE', 45),
    ship('ms-isha', 'me-isha', 'mt-vikram', 'ACTIVE', 25),
    ship('ms-aman', 'me-aman', 'mt-sneha', 'ACTIVE', 20),
    ship('ms-tanvi-req', 'me-tanvi', 'mt-meera', 'REQUESTED', 1, {
      message: 'I want to land an ML internship and need a roadmap for deep learning projects.',
    }),
    ship('ms-tanvi-req2', 'me-tanvi', 'mt-divya', 'REQUESTED', 0, {
      message: 'Looking for feedback on my first ML web app and how to present it.',
    }),
  ]

  const session = (id, mentorship_id, topic, when, extra = {}) => ({
    id,
    mentorship_id,
    topic,
    scheduled_at: when,
    duration_mins: 60,
    meeting_link: 'https://meet.google.com/abc-defg-hij',
    agenda: '',
    status: new Date(when) < new Date() ? 'COMPLETED' : 'SCHEDULED',
    feedback: null,
    mentor_log: null,
    ...extra,
  })
  const feedback = (sentiment, comment, days) => ({ sentiment, comment, submitted_at: ago(days) })
  const log = (meeting_number, category, notes, days) => ({ meeting_number, category, notes, submitted_at: ago(days) })

  const sessions = [
    session('se-1', 'ms-priya', 'Intro call', ago(17, 18), {
      feedback: feedback('POSITIVE', 'Very clear plan, loved the resources.', 17),
      mentor_log: log(1, 'POSITIVE', 'For next session be prepared with examples.', 17),
    }),
    session('se-2', 'ms-priya', 'Career chat', ago(11, 18), {
      feedback: feedback('NEUTRAL', 'Useful, but felt a bit rushed.', 11),
    }),
    session('se-3', 'ms-priya', 'DSA roadmap', ago(4, 18), {
      mentor_log: log(3, 'PROGRESS', 'Install all requirements before the sessions.', 4),
    }),
    session('se-4', 'ms-priya', 'Mock interview', ahead(2)),
    session('se-5', 'ms-priya', 'Resume review', ahead(6, 20)),
    session('se-6', 'ms-arjun', 'Research directions', ago(26, 17), {
      feedback: feedback('POSITIVE', 'Great overview of the field.', 26),
      mentor_log: log(1, 'POSITIVE', 'Shortlist three labs for next time.', 26),
    }),
    session('se-7', 'ms-arjun', 'Paper reading', ago(19, 17), {
      feedback: feedback('NEGATIVE', 'We could not cover much; connection kept dropping.', 19),
      mentor_log: log(2, 'NEEDS_ATTENTION', 'Agreed to reschedule. Limited progress this time.', 19),
    }),
    session('se-8', 'ms-karan', 'PM case practice', ago(33, 19), {
      feedback: feedback('POSITIVE', 'Exactly what I needed before the interview.', 33),
      mentor_log: log(1, 'POSITIVE', 'Strong structure; work on metrics.', 33),
    }),
    session('se-9', 'ms-karan', 'Offer discussion', ago(8, 19), {
      feedback: feedback('POSITIVE', 'Very helpful for negotiating my offer.', 8),
      mentor_log: log(2, 'POSITIVE', 'All goals met. Ready to close.', 8),
    }),
    session('se-10', 'ms-isha', 'SOP review', ago(14, 20), {
      mentor_log: log(1, 'PROGRESS', 'First draft reviewed.', 14),
    }),
    session('se-11', 'ms-aman', 'Project scoping', ago(40, 20)),
    session('se-12', 'ms-aman', 'Portfolio review', ago(2, 20)),
  ]

  const end_requests = [
    {
      id: 'er-arjun',
      mentorship_id: 'ms-arjun',
      initiated_by: 'me-arjun',
      reason: 'INACTIVE_COMMUNICATION',
      exit_feedback: "We haven't been able to meet for three weeks.",
      requested_at: new Date(Date.now() - 18 * 3600000).toISOString(),
      confirm_deadline: new Date(Date.now() + (4 * 24 + 6) * 3600000).toISOString(),
      confirmed_at: null,
      status: 'PENDING',
    },
  ]

  const escalation = (id, type, days, extra) => ({
    id,
    type,
    mentee_id: null,
    mentorship_id: null,
    author_id: null,
    requested_topic: '',
    reason: '',
    wants: '',
    message: '',
    status: 'OPEN',
    resolved_by: null,
    created_at: ago(days),
    resolved_at: null,
    ...extra,
  })

  const escalations = [
    escalation('es-neel', 'STALLED', 3, {
      mentee_id: 'me-neel', author_id: 'me-neel', requested_topic: 'Product design',
      reason: 'No matching mentor',
      message: 'I want guidance on moving from programming into product design roles.',
    }),
    escalation('es-dev', 'STALLED', 2, {
      mentee_id: 'me-dev', author_id: 'me-dev', requested_topic: 'PhD in Economics',
      reason: 'Mentors at capacity',
      message: 'I want to prepare for a PhD in Economics and need guidance on applications.',
    }),
    escalation('es-ritika', 'STALLED', 1, {
      mentee_id: 'me-ritika', author_id: 'me-ritika', requested_topic: 'Communication skills',
      reason: 'Requested mentor declined',
      message: 'I want to improve my communication skills for client-facing roles.',
    }),
    escalation('es-karan', 'CONFLICT', 2, {
      mentee_id: 'me-karan', mentorship_id: 'ms-karan', author_id: 'me-karan', wants: 'Completion',
      reason: 'Mentorship done',
      message: 'We finished everything we planned, but my mentor has not confirmed the closure.',
    }),
    escalation('es-isha', 'CONFLICT', 1, {
      mentee_id: 'me-isha', mentorship_id: 'ms-isha', author_id: 'me-isha', wants: 'Change Mentor',
      reason: 'Not available',
      message: 'My mentor has exams and cannot meet this month. I would like a different mentor.',
    }),
    escalation('es-aman', 'CONFLICT', 3, {
      mentee_id: 'me-aman', mentorship_id: 'ms-aman', author_id: 'mt-sneha', wants: 'Cancellation',
      reason: 'Mentor not available',
      message: 'My role has changed and I can no longer give enough time. The mentee disputed my request.',
    }),
  ]

  const notifications = [
    {
      id: 'no-1', user_id: 'me-priya', text: 'Rahul Verma scheduled "Mock interview".',
      link: '/mentee/sessions', read: false, created_at: ago(1),
    },
    {
      id: 'no-2', user_id: 'mt-meera', text: 'Tanvi Gupta requested you as a mentor.',
      link: '/mentor/dashboard', read: false, created_at: ago(1),
    },
    {
      id: 'no-3', user_id: 'mt-anil', text: 'Arjun Mehta asked to end your mentorship. Please respond.',
      link: '/mentor/end-mentorship/er-arjun', read: false, created_at: ago(0),
    },
    {
      id: 'no-4', user_id: 'mt-rahul', text: 'Admin asked if you can take another mentee.',
      link: '/mentor/dashboard', read: false, created_at: ago(1),
    },
    {
      id: 'no-5', user_id: 'admin-1', text: '3 mentees need a mentor assigned manually.',
      link: '/admin/escalations', read: false, created_at: ago(1),
    },
  ]

  const message = (id, mentorship_id, sender_id, text, created_at, read = true) => ({
    id, mentorship_id, sender_id, text, created_at, read,
  })
  const hoursAgo = (hours) => new Date(Date.now() - hours * 3600000).toISOString()

  const messages = [
    message('msg-1', 'ms-priya', 'mt-rahul', 'Hi Priya, glad we matched! What would you like to focus on first?', ago(20, 11)),
    message('msg-2', 'ms-priya', 'me-priya', 'Thanks Rahul! Mainly backend interviews. I struggle most with DSA rounds.', ago(20, 12)),
    message('msg-3', 'ms-priya', 'mt-rahul', "That's very fixable. Let's start with a roadmap on our next call.", ago(20, 13)),
    message('msg-4', 'ms-priya', 'me-priya', 'I finished the arrays and strings sets you shared. Should I move on to trees?', hoursAgo(26)),
    message('msg-5', 'ms-priya', 'mt-rahul', 'Nice work. Yes, start trees, and keep two easy problems for warm-up before the mock interview.', hoursAgo(3), false),
    message('msg-6', 'ms-arjun', 'me-arjun', 'Hi, are you free to reschedule this week?', ago(9, 16)),
    message('msg-7', 'ms-karan', 'mt-kavya', 'Congratulations on the offer, Karan!', ago(7, 10)),
    message('msg-8', 'ms-karan', 'me-karan', 'Thank you! I could not have prepared without your help.', ago(7, 12)),
  ]

  // Alumni emails pre-populated by the programme, used by the "Become a mentor" page.
  const alumni_invites = [
    { email: 'neha.menon@alumni.iitm.ac.in', full_name: 'Neha Menon', graduation_year: 2023, used: false },
    { email: 'arvind.bose@alumni.iitm.ac.in', full_name: 'Arvind Bose', graduation_year: 2022, used: false },
    { email: 'gauri.shah@alumni.iitm.ac.in', full_name: 'Gauri Shah', graduation_year: 2021, used: false },
  ]

  return {
    currentUserId: null,
    users,
    mentorships,
    sessions,
    end_requests,
    escalations,
    admin_actions: [],
    notifications,
    messages,
    alumni_invites,
  }
}

// Shown on the login page so anyone can walk through each role and state.
export const demoAccounts = [
  { group: 'Mentee', label: 'Priya Sharma: matched with a mentor', email: '21f1000123@ds.study.iitm.ac.in' },
  { group: 'Mentee', label: 'Tanvi Gupta: no mentor, 2 open requests', email: '22f1000311@ds.study.iitm.ac.in' },
  { group: 'Mentee', label: 'Arjun Mehta: asked to end mentorship', email: '21f1000245@ds.study.iitm.ac.in' },
  { group: 'Mentee', label: 'Aditi Nair: account under review', email: '24f1000111@ds.study.iitm.ac.in' },
  { group: 'Mentee', label: 'Yash Malik: registration rejected', email: '24f1000555@ds.study.iitm.ac.in' },
  { group: 'Mentor', label: 'Rahul Verma: active mentee, extra-capacity prompt', email: 'rahul.v@alumni.iitm.ac.in' },
  { group: 'Mentor', label: 'Meera Joshi: no mentee, 1 incoming request', email: 'meera.j@alumni.iitm.ac.in' },
  { group: 'Mentor', label: 'Dr. Anil Rao: mentee requested to end', email: 'anil.r@alumni.iitm.ac.in' },
  { group: 'Admin', label: 'Programme Admin', email: 'admin@study.iitm.ac.in' },
]
