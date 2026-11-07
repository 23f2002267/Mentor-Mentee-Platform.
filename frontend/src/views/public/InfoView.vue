<script setup>
defineProps({ page: { type: String, required: true } })
</script>

<template>
  <div class="container py-4" style="max-width: 760px">
    <template v-if="page === 'help'">
      <h1 class="h3 mb-3">Help</h1>
      <h2 class="h6">I can't log in</h2>
      <p class="text-secondary">Use the email you registered with. If you've forgotten your password, contact the programme office to reset it.</p>
      <h2 class="h6">My account is still under review</h2>
      <p class="text-secondary">Admins usually review new accounts within 48 hours. You'll get an email with the decision.</p>
      <h2 class="h6">My application was rejected</h2>
      <p class="text-secondary">Log in to read the admin's feedback, update your details and resubmit.</p>
      <h2 class="h6">The mentorship isn't working</h2>
      <p class="text-secondary">Choose "End Mentorship" on your dashboard and share feedback. If you can't agree, an admin will step in.</p>
    </template>
    <template v-else>
      <h1 class="h3 mb-3">Privacy</h1>
      <p class="text-secondary">Student IDs and alumni proofs are visible only to programme administrators.</p>
      <p class="text-secondary">Contact details stay hidden until both mentor and mentee confirm a match.</p>
      <p class="text-secondary">Session feedback is qualitative and visible to the people involved and to authorised administrators.</p>
    </template>
    <RouterLink to="/">Back to home</RouterLink>
  </div>
</template>
