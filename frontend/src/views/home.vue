<script setup>
import { ref, computed } from 'vue'
import { db, approvedMentors, mentorHeadline, fullName, TOPICS } from '../usermentoring.js'

const emit = defineEmits(['login', 'signup'])
const filter = ref('')
const mentors = computed(() => approvedMentors().filter((m) => !filter.value || m.topics.includes(filter.value)))
const pairs = computed(() => db.matches.filter((m) => m.status === 'approved').length)
const students = computed(() => db.students.filter((s) => s.status === 'approved').length)
const initials = (m) => (m.firstName[0] || '') + (m.lastName?.[0] || '')

const features = [
  { t: 'Verified people', d: 'Every student and mentor is checked by an admin before they can join.', p: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z M9 12l2 2 4-4' },
  { t: 'Your choice of mentor', d: 'Browse approved mentors by topic and send a request to the one you like.', p: 'M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 M8.5 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M17 11l2 2 4-4' },
  { t: 'Private chat', d: 'Chat and contact details unlock only after the mentor accepts.', p: 'M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z' },
  { t: 'Honest feedback', d: 'Written feedback only. No scores or ratings, and concerns go to the admin.', p: 'M12 20h9 M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z' }
]
const steps = [
  { t: 'Register', d: 'Create a student or mentor account.' },
  { t: 'Get verified', d: 'The admin reviews and approves your account.' },
  { t: 'Send a request', d: 'Students pick a mentor. Mentors accept or decline.' },
  { t: 'Learn together', d: 'Chat, meet and share feedback once paired.' }
]
</script>

<template>
  <div class="home">
    <header class="nav">
      <div class="nav-in">
        <div class="logo"><span class="mark">M</span><span>Mentor<em>Connect</em></span></div>
        <nav class="links" aria-label="Sections"><a href="#mentors">Mentors</a><a href="#how">How it works</a></nav>
        <div class="row">
          <button class="btn sm" @click="emit('login')">Log in</button>
          <button class="btn primary sm" @click="emit('signup', 'student')">Get started</button>
        </div>
      </div>
    </header>

    <section class="hero">
      <div>
        <span class="pill">For IITM BS students and graduates</span>
        <h1 class="big">Real guidance from graduates who have <em class="accent">done it</em></h1>
        <p class="lead">MentorConnect pairs IITM BS students with graduate volunteers for course choices, projects, internships and careers.</p>
        <div class="row" style="margin-top:1.5rem">
          <button class="btn primary" @click="emit('signup', 'student')">I'm a student <span class="arr">→</span></button>
          <button class="btn" @click="emit('signup', 'mentor')">Become a mentor <span class="arr">→</span></button>
        </div>
        <p class="hand" style="margin-top:1.4rem">free, verified and private</p>
      </div>

      <div class="art" aria-hidden="true">
        <svg viewBox="0 0 320 400" class="person">
          <path d="M20 400V180a140 140 0 0 1 280 0v220z" fill="#a9a5f5" />
          <path d="M60 400c0-70 45-110 100-110s100 40 100 110z" fill="#14264f" />
          <path d="M135 292l25 38 25-38z" fill="#fff" />
          <rect x="145" y="250" width="30" height="48" rx="12" fill="#e3b08f" />
          <ellipse cx="160" cy="215" rx="48" ry="55" fill="#f1c4a6" />
          <path d="M112 212c-4-52 30-74 60-70 32 4 52 28 48 70-8-24-22-34-50-34-28 0-48 12-58 34z" fill="#2b2118" />
          <circle cx="145" cy="224" r="3.2" fill="#2b2118" /><circle cx="175" cy="224" r="3.2" fill="#2b2118" />
          <path d="M148 240q12 10 24 0" stroke="#2b2118" stroke-width="3" fill="none" stroke-linecap="round" />
          <path d="M122 168v20c0 14 76 14 76 0v-20l-38 16z" fill="#a8330f" />
          <path d="M86 152l74-32 74 32-74 32z" fill="#d2441c" />
          <path d="M228 154v40" stroke="#f5b301" stroke-width="3" /><circle cx="228" cy="198" r="5" fill="#f5b301" />
        </svg>
        <div class="float f1"><span class="fi">✓</span><div><b>{{ approvedMentors().length }}</b><small>approved mentors</small></div></div>
        <div class="float f2"><span class="fi o">★</span><div><b>{{ pairs }}</b><small>active pairings</small></div></div>
      </div>
    </section>

    <section class="sec">
      <div class="strip">
        <div><b>{{ approvedMentors().length }}</b><span>Verified mentors</span></div>
        <div><b>{{ students }}</b><span>Verified students</span></div>
        <div><b>{{ pairs }}</b><span>Active pairings</span></div>
        <div><b>{{ TOPICS.length }}</b><span>Topics covered</span></div>
      </div>
    </section>

    <section class="sec">
      <div class="head"><h2>Built for trust and <em class="accent">simplicity</em></h2><p class="muted">Everything a good mentoring relationship needs, nothing it doesn't.</p></div>
      <div class="grid g4">
        <div v-for="f in features" :key="f.t" class="card feat">
          <span class="ficon"><svg class="ico" viewBox="0 0 24 24"><path :d="f.p" /></svg></span>
          <h3>{{ f.t }}</h3><p class="muted small">{{ f.d }}</p>
        </div>
      </div>
    </section>

    <section id="mentors" class="sec">
      <div class="head"><h2>Meet our <em class="accent">mentors</em></h2><p class="muted">Approved IITM BS graduates who volunteer their time.</p></div>
      <div class="chips" role="group" aria-label="Filter by topic" style="margin-bottom:1.2rem">
        <button class="chip" :class="{ on: !filter }" @click="filter = ''">All</button>
        <button v-for="t in TOPICS" :key="t" class="chip" :class="{ on: filter === t }" @click="filter = t">{{ t }}</button>
      </div>
      <div v-if="mentors.length" class="grid g3">
        <article v-for="m in mentors" :key="m.id" class="card">
          <div class="row" style="flex-wrap:nowrap;margin-bottom:.7rem">
            <span class="ava big-ava"><img v-if="m.photo" :src="m.photo" alt="" />{{ m.photo ? '' : initials(m) }}</span>
            <div><h3 style="margin:0">{{ fullName(m) }}</h3><p class="muted small">{{ mentorHeadline(m) }}</p></div>
          </div>
          <p class="small muted">{{ m.years }} years experience · {{ m.hours }} per week</p>
          <p class="chips" style="margin:.7rem 0 .9rem"><span v-for="t in m.topics" :key="t" class="tag">{{ t }}</span></p>
          <span class="badge" :class="m.available ? 'b-ok' : 'b-warn'">{{ m.available ? 'Available' : 'Not taking mentees' }}</span>
        </article>
      </div>
      <p v-else class="empty">No mentors to show yet. Approved mentors will appear here.</p>
    </section>

    <section id="how" class="sec">
      <div class="head"><h2>How it <em class="accent">works</em></h2></div>
      <ol class="grid g4 steps">
        <li v-for="(s, i) in steps" :key="s.t" class="card"><span class="num">{{ i + 1 }}</span><h3>{{ s.t }}</h3><p class="muted small">{{ s.d }}</p></li>
      </ol>
    </section>

    <section class="sec">
      <div class="cta">
        <div><h2>Graduated from IITM BS?</h2><p>Share what you know with the next batch. A few hours a week is enough.</p></div>
        <button class="btn accent" @click="emit('signup', 'mentor')">Become a mentor <span class="arr">→</span></button>
      </div>
    </section>

    <footer class="foot">
      <div class="logo"><span class="mark">M</span><span>Mentor<em>Connect</em></span></div>
      <p class="small muted">© MentorConnect · IITM BS student project</p>
      <button class="linkbtn small" @click="emit('login')">Admin login</button>
    </footer>
  </div>
</template>

<style scoped>
.nav { position: sticky; top: 0; z-index: 20; background: rgba(246, 241, 238, .8); backdrop-filter: blur(12px); border-bottom: 1px solid rgba(20, 38, 79, .07); }
.nav-in { max-width: 1160px; margin: 0 auto; padding: .8rem 1.5rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.links { display: flex; gap: 1.6rem; }
.links a { color: var(--navy); text-decoration: none; font-weight: 500; }
.links a:hover { color: var(--orange); }
.hero { max-width: 1160px; margin: 0 auto; padding: 3.5rem 1.5rem 2.5rem; display: grid; grid-template-columns: 1.15fr 1fr; gap: 2rem; align-items: center; }
.pill { display: inline-block; padding: .3rem .9rem; border-radius: 999px; background: #fff; border: 1px solid var(--line); font-size: .82rem; font-weight: 600; color: var(--navy); box-shadow: var(--shadow-sm); }
.big { font-size: clamp(2.2rem, 4.6vw, 3.5rem); margin: 1rem 0; }
.lead { max-width: 48ch; font-size: 1.08rem; color: var(--muted); }
.art { position: relative; display: grid; place-items: end center; min-height: 400px; }
.person { width: min(100%, 330px); display: block; }
.float { position: absolute; display: flex; gap: .7rem; align-items: center; background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: .7rem 1rem; box-shadow: var(--shadow); }
.float b { display: block; font: 700 1.35rem/1 'Playfair Display', serif; color: var(--navy); }
.float small { color: var(--muted); font-size: .78rem; }
.fi { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 10px; background: var(--okbg); color: var(--ok); font-weight: 700; }
.fi.o { background: var(--orange-soft); color: var(--orange); }
.f1 { top: 40px; left: 0; } .f2 { bottom: 70px; right: 0; }
.sec { max-width: 1160px; margin: 0 auto; padding: 2.2rem 1.5rem; }
.head { margin-bottom: 1.4rem; }
.strip { display: grid; grid-template-columns: repeat(4, 1fr); background: #fff; border: 1px solid var(--line); border-radius: var(--r); box-shadow: var(--shadow); }
.strip div { padding: 1.4rem; text-align: center; border-right: 1px solid var(--line); }
.strip div:last-child { border-right: none; }
.strip b { display: block; font: 700 2.1rem/1.1 'Playfair Display', serif; color: var(--navy); }
.strip span { color: var(--muted); font-size: .88rem; }
.feat .ficon { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 14px; background: var(--lav-soft); color: var(--navy-2); margin-bottom: .9rem; }
.feat .ico { width: 22px; height: 22px; }
.big-ava { width: 48px; height: 48px; font-size: 1rem; overflow: hidden; }
.big-ava img { width: 100%; height: 100%; object-fit: cover; }
.steps { list-style: none; padding: 0; margin: 0; }
.num { display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; background: var(--navy); color: #fff; font-weight: 700; margin-bottom: .8rem; }
.cta { position: relative; overflow: hidden; background: radial-gradient(400px 260px at 100% 0, rgba(169, 165, 245, .45), transparent 70%), linear-gradient(135deg, var(--navy), var(--navy-9)); color: #fff; border-radius: 26px; padding: 2.4rem; display: flex; justify-content: space-between; align-items: center; gap: 1.5rem; flex-wrap: wrap; box-shadow: var(--shadow-lg); }
.cta h2 { color: #fff; margin-bottom: .3rem; } .cta p { color: #cfd7ec; }
.foot { max-width: 1160px; margin: 1.5rem auto 0; padding: 1.8rem 1.5rem 2.2rem; border-top: 1px solid var(--line); display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; }
@media (max-width: 900px) { .hero { grid-template-columns: 1fr; padding-top: 2rem; } .art { min-height: 340px; } .links { display: none; } .strip { grid-template-columns: repeat(2, 1fr); } .strip div:nth-child(2) { border-right: none; } .strip div:nth-child(-n+2) { border-bottom: 1px solid var(--line); } }
</style>