<script setup>
import { MentorDomainGroups, SecondaryCategories } from '@/constants/enums'

const promises = [
  { icon: 'bi-person-check', title: 'One-to-one', text: 'One mentor for one mentee' },
  { icon: 'bi-patch-check', title: 'Verified people', text: 'Admins check every account' },
  { icon: 'bi-shield-lock', title: 'Private contact', text: 'Shared after both confirm' },
  { icon: 'bi-chat-left-text', title: 'No star ratings', text: 'Written feedback only' },
]

const categoryIcons = {
  JOB_CAREER: 'bi-briefcase',
  SKILL_ACQUISITION: 'bi-tools',
  COURSE_ACADEMIC_PREP: 'bi-book',
}
const categoryIntros = {
  JOB_CAREER: 'Choose a direction, prepare for interviews or plan your next degree.',
  SKILL_ACQUISITION: 'Build practical skills with someone who uses them at work.',
  COURSE_ACADEMIC_PREP: 'Get unstuck on the foundations and choose your courses well.',
}
const categories = MentorDomainGroups.map((group) => ({
  ...group,
  icon: categoryIcons[group.key],
  intro: categoryIntros[group.key],
  topics: SecondaryCategories[group.key],
}))

const steps = [
  {
    title: 'Register and verify',
    text: 'Students sign up with their @ds.study.iitm.ac.in email. Alumni join with their alumni email.',
  },
  {
    title: 'Get matched',
    text: 'Automatic matching by career, skill or course goal. Admins pair special cases through escalation.',
  },
  {
    title: 'Grow together',
    text: 'Log sessions, track progress and close out the mentorship together.',
  },
]

const audiences = [
  {
    id: 'students',
    icon: 'bi-mortarboard',
    title: 'For students',
    lead: 'Get guidance from someone who has been through the programme.',
    points: [
      'Tell us your goal and see mentors who fit it',
      'Send a mentor a short note about what you need',
      'Ask an admin to find someone if no mentor fits',
      'Raise concerns and change mentors through a clear process',
    ],
    cta: 'Register as Student (Mentee)',
    to: '/register/mentee',
    primary: true,
  },
  {
    id: 'alumni',
    icon: 'bi-person-badge',
    title: 'For alumni',
    lead: 'Share what you wish someone had told you, at a pace that suits you.',
    points: [
      'Your alumni details are already filled in',
      'Choose the domains you are happy to mentor in',
      'Read what a student needs before you accept',
      'Stay in control: take on more only if you opt in',
    ],
    cta: 'Join as Alumni Mentor',
    to: '/register/mentor',
    primary: false,
  },
]

const journey = [
  { icon: 'bi-unlock', title: 'Connect your way', text: 'Once the match is confirmed, contact details unlock so you can talk on a channel you both agree on.' },
  { icon: 'bi-calendar-check', title: 'Keep sessions on track', text: 'Mentors schedule sessions and share meeting links. Upcoming sessions and past notes stay in one place.' },
  { icon: 'bi-pencil-square', title: 'Reflect in your own words', text: 'After a session, both of you share written feedback. Nobody gets a score.' },
  { icon: 'bi-flag', title: 'Close it properly', text: 'Finished, or not working out? Either of you can ask to end it, and the other person confirms.' },
  { icon: 'bi-life-preserver', title: 'Admins are there to help', text: 'If you disagree, or a request gets no reply within 5 days, a programme administrator steps in.' },
  { icon: 'bi-arrow-repeat', title: 'Not the right fit?', text: 'Your feedback is reviewed first, then you can be considered for another suitable mentor.' },
]

const faqs = [
  {
    q: 'Who can register?',
    a: 'Current IITM BS students register as mentees. IITM BS graduates join as mentors using their pre-populated alumni email.',
  },
  {
    q: 'How long does verification take?',
    a: 'An administrator reviews your student ID, usually within 48 hours. You will get an email once a decision is made.',
  },
  {
    q: 'What if no mentor fits what I need?',
    a: 'Choose "Other" when you register, or use "Ask Admin for Mentor" on your dashboard. An administrator will look for someone and pair you manually.',
  },
  {
    q: 'When can I see my mentor’s contact details?',
    a: 'Contact details unlock only after both sides confirm the match.',
  },
  {
    q: 'How many mentees does a mentor take?',
    a: 'Normally one. If no suitable mentor is free, a mentor may be asked to take one more, and it is always their choice.',
  },
  {
    q: 'What if the mentorship isn’t working?',
    a: 'Either side can request to end it with written feedback. The other person confirms, or an administrator steps in.',
  },
  {
    q: 'Are mentors rated?',
    a: 'No. We collect meeting counts and qualitative feedback only, with no star or numeric ratings.',
  },
]
</script>

<template>
  <div>
    <!-- Hero -->
    <section id="about" class="hero">
      <div class="container landing-container">
        <div class="row align-items-center g-4 g-lg-5">
          <div class="col-lg-7">
            <p class="eyebrow">For the IITM BS community</p>
            <h1 class="hero-title">Mentorship from IITM BS alumni who've been there</h1>
            <p class="hero-lead">
              Get matched with alumni for career guidance, skill building and course prep, all within the IITM BS community.
            </p>
            <div class="d-flex flex-wrap gap-3">
              <RouterLink class="btn btn-primary btn-lg" to="/register/mentee">Register as Student (Mentee)</RouterLink>
              <RouterLink class="btn btn-outline-primary btn-lg" to="/register/mentor">Join as Alumni Mentor</RouterLink>
            </div>
            <p class="small text-secondary mt-3 mb-0">
              Already have an account? <RouterLink to="/login">Log in</RouterLink>
            </p>
          </div>

          <div class="col-lg-5">
            <div class="hero-art">
              <div class="match-card">
                <div class="d-flex justify-content-between align-items-center mb-3">
                  <span class="small fw-semibold text-secondary">Example match</span>
                  <span class="status-pill pill-success"><i class="bi bi-check-circle" aria-hidden="true"></i>Matched &amp; Active</span>
                </div>
                <div class="d-flex align-items-center gap-3 mb-3">
                  <span class="avatar match-avatar">RV</span>
                  <div>
                    <div class="fw-bold">Rahul Verma</div>
                    <div class="small text-secondary">Alma mater: IITM BS, 2023</div>
                    <div class="small text-secondary">Data Scientist, Acme</div>
                  </div>
                </div>
                <div class="d-flex flex-wrap gap-2 mb-3">
                  <span class="chip">Tech / AI</span>
                  <span class="chip">Interview Prep</span>
                </div>
                <div class="match-next">
                  <i class="bi bi-calendar-event" aria-hidden="true"></i>
                  <span><strong>Next session:</strong> Mock interview</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- What the programme promises -->
    <section class="promise-strip" aria-label="What to expect">
      <div class="container landing-container">
        <div class="row row-cols-2 row-cols-lg-4 g-4">
          <div v-for="item in promises" :key="item.title" class="col d-flex gap-2">
            <i class="bi promise-icon" :class="item.icon" aria-hidden="true"></i>
            <div>
              <div class="fw-bold small">{{ item.title }}</div>
              <div class="small text-secondary">{{ item.text }}</div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Guidance areas -->
    <section class="landing-section">
      <div class="container landing-container">
        <h2 class="section-heading">What you can get help with</h2>
        <p class="section-lead">Pick one main area when you register. It shapes the mentors we recommend.</p>
        <div class="row g-3">
          <div v-for="category in categories" :key="category.key" class="col-md-4">
            <div class="topic-card h-100">
              <i class="bi topic-icon" :class="category.icon" aria-hidden="true"></i>
              <h3 class="h6 fw-bold mt-3">{{ category.label }}</h3>
              <p class="small text-secondary">{{ category.intro }}</p>
              <div class="d-flex flex-wrap gap-2">
                <span v-for="topic in category.topics" :key="topic" class="chip topic-chip">{{ topic }}</span>
              </div>
            </div>
          </div>
        </div>
        <div class="notice notice-warning mt-3">
          <strong>Looking for something else?</strong> Choose "Other" and describe what you need. An administrator will pair you manually.
        </div>
      </div>
    </section>

    <!-- How it works -->
    <section id="how-it-works" class="landing-section section-muted">
      <div class="container landing-container">
        <h2 class="section-heading">How it works</h2>
        <p class="section-lead">Three steps from sign-up to your first conversation.</p>
        <ol class="steps">
          <li v-for="(step, index) in steps" :key="step.title" class="step">
            <span class="step-number" aria-hidden="true">{{ index + 1 }}</span>
            <h3 class="h6 fw-bold">{{ step.title }}</h3>
            <p class="small mb-0">{{ step.text }}</p>
          </li>
        </ol>
      </div>
    </section>

    <!-- Audiences -->
    <section class="landing-section">
      <div class="container landing-container">
        <h2 class="section-heading">Made for both sides of the conversation</h2>
        <p class="section-lead">Whether you are looking for guidance or ready to give it.</p>
        <div class="row g-4">
          <div v-for="audience in audiences" :key="audience.id" class="col-md-6">
            <div class="audience-card h-100" :class="{ 'audience-card-primary': audience.primary }">
              <i class="bi topic-icon" :class="audience.icon" aria-hidden="true"></i>
              <h3 class="h4 mt-3">{{ audience.title }}</h3>
              <p class="text-secondary">{{ audience.lead }}</p>
              <ul class="check-list">
                <li v-for="point in audience.points" :key="point">
                  <i class="bi bi-check-lg" aria-hidden="true"></i>{{ point }}
                </li>
              </ul>
              <RouterLink class="btn mt-auto align-self-start" :class="audience.primary ? 'btn-primary' : 'btn-outline-primary'" :to="audience.to">
                {{ audience.cta }}
              </RouterLink>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- During a mentorship -->
    <section class="landing-section section-maroon">
      <div class="container landing-container">
        <h2 class="section-heading text-white">What a mentorship looks like</h2>
        <p class="section-lead maroon-lead">Simple enough to stay out of your way, with support when you need it.</p>
        <div class="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">
          <div v-for="item in journey" :key="item.title" class="col">
            <div class="journey-item">
              <i class="bi" :class="item.icon" aria-hidden="true"></i>
              <h3 class="h6 fw-bold text-white mt-2">{{ item.title }}</h3>
              <p class="small mb-0">{{ item.text }}</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- FAQ -->
    <section id="faq" class="landing-section">
      <div class="container landing-container faq-container">
        <h2 class="section-heading">FAQ</h2>
        <p class="section-lead">Quick answers before you sign up.</p>
        <details v-for="(item, index) in faqs" :key="item.q" class="faq-item" :open="index === 0">
          <summary>
            {{ item.q }}
            <i class="bi bi-chevron-down" aria-hidden="true"></i>
          </summary>
          <p class="text-secondary mb-0 mt-2">{{ item.a }}</p>
        </details>
      </div>
    </section>

    <!-- Final call to action -->
    <section class="landing-section pt-0">
      <div class="container landing-container">
        <div class="closing-card">
          <h2 class="h3 fw-bold">Ready to get started?</h2>
          <p class="mb-4">Register in a few minutes. An administrator usually reviews new accounts within 48 hours.</p>
          <div class="d-flex flex-wrap justify-content-center gap-3">
            <RouterLink class="btn btn-primary btn-lg" to="/register/mentee">Register as Student (Mentee)</RouterLink>
            <RouterLink class="btn btn-neutral btn-lg" to="/register/mentor">Join as Alumni Mentor</RouterLink>
          </div>
          <p class="small text-secondary mt-4 mb-0">For students and alumni of the IITM BS Degree in Data Science and Applications</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.landing-container { max-width: 1080px; }
.faq-container { max-width: 780px; }

.hero { padding: 4rem 0; background: linear-gradient(180deg, var(--brand-tint) 0%, #fff 100%); }
.eyebrow { color: var(--brand); font-weight: 700; font-size: 0.85rem; letter-spacing: 0.02em; margin-bottom: 0.75rem; }
.hero-title { font-size: clamp(2.1rem, 4.5vw, 3.2rem); font-weight: 700; line-height: 1.15; margin-bottom: 1.1rem; text-wrap: balance; }
.hero-lead { font-size: 1.15rem; color: #444; margin-bottom: 1.75rem; }

/* Same maroon dotted look as the course cards on the IITM portal */
.hero-art,
.section-maroon {
  background-color: var(--maroon-deep);
  background-image: radial-gradient(circle, rgba(226, 80, 80, 0.32) 2px, transparent 2.5px);
  background-size: 22px 22px;
}
.hero-art { position: relative; overflow: hidden; border-radius: 1rem; padding: 3.25rem 1.5rem; }
.hero-art::before { content: ''; position: absolute; left: -70px; bottom: -90px; width: 260px; height: 260px; border-radius: 50%; background: rgba(163, 29, 51, 0.75); }
.match-card { position: relative; background: #fff; border-radius: 0.75rem; padding: 1.25rem; box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35); }
.match-avatar { width: 56px; height: 56px; font-size: 1rem; }
.match-next { display: flex; gap: 0.5rem; background: var(--info-tint); color: var(--info-ink); border-radius: 0.5rem; padding: 0.55rem 0.75rem; font-size: 0.85rem; }

.promise-strip { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 1.5rem 0; }
.promise-icon { color: var(--brand); font-size: 1.35rem; line-height: 1.2; }

.landing-section { padding: 4rem 0; }
.section-muted { background: var(--surface-muted); }
.section-heading { font-size: 1.75rem; font-weight: 700; margin-bottom: 0.4rem; }
.section-lead { color: #555; font-size: 1.02rem; margin-bottom: 2rem; }

.topic-card { border: 1px solid var(--line); border-radius: 0.75rem; padding: 1.4rem; background: #fff; }
.topic-icon { display: inline-flex; align-items: center; justify-content: center; width: 2.6rem; height: 2.6rem; border-radius: 0.6rem; background: var(--brand-tint); color: var(--brand); font-size: 1.25rem; }
.topic-chip { font-size: 0.78rem; padding: 0.1rem 0.65rem; }

.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.25rem; list-style: none; padding: 0; margin: 0; }
.step { position: relative; background: var(--brand-tint); border: 1px solid var(--brand-border); border-radius: 0.75rem; padding: 1.4rem; }
.step-number { display: inline-flex; align-items: center; justify-content: center; width: 2.2rem; height: 2.2rem; margin-bottom: 0.75rem; border-radius: 50%; background: var(--brand); color: #fff; font-weight: 700; }

.audience-card { display: flex; flex-direction: column; align-items: flex-start; border: 1px solid var(--line); border-radius: 0.75rem; padding: 1.75rem; background: #fff; }
.audience-card-primary { border: 2px solid var(--brand); }
.check-list { list-style: none; padding: 0; margin: 0 0 1.5rem; font-size: 0.93rem; }
.check-list li { display: flex; gap: 0.5rem; margin-bottom: 0.55rem; }
.check-list i { color: var(--success-ink); }

.section-maroon { color: #f3dfe0; }
.maroon-lead { color: #f3dfe0; }
.journey-item { height: 100%; background: rgba(58, 10, 16, 0.82); border: 1px solid rgba(255, 255, 255, 0.18); border-radius: 0.75rem; padding: 1.25rem; }
.journey-item > i { font-size: 1.4rem; color: #ffb3b3; }

.faq-item { border-bottom: 1px solid var(--line); padding: 1rem 0.25rem; }
.faq-item summary { display: flex; justify-content: space-between; align-items: center; gap: 1rem; font-weight: 600; cursor: pointer; list-style: none; }
.faq-item summary::-webkit-details-marker { display: none; }
.faq-item summary i { color: #666; transition: transform 0.15s; }
.faq-item[open] summary i { transform: rotate(180deg); }

.closing-card { text-align: center; background: var(--brand-tint); border: 1px solid var(--brand-border); border-radius: 1rem; padding: 3rem 1.5rem; }

@media (prefers-reduced-motion: reduce) {
  .faq-item summary i { transition: none; }
}

@media (max-width: 767.98px) {
  .hero { padding: 2.5rem 0; }
  .landing-section { padding: 2.75rem 0; }
  .steps { grid-template-columns: 1fr; }
  .hero-art { padding: 2rem 1rem; }
}
</style>
