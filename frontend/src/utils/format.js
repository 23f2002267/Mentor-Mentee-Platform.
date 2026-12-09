const DAY = 86400000

export function initials(name = '') {
  return name
    .replace(/^Dr\.?\s+/i, '')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

export function firstName(name = '') {
  return name.replace(/^Dr\.?\s+/i, '').split(/\s+/)[0]
}

export function timeAgo(iso) {
  const days = Math.floor((Date.now() - new Date(iso)) / DAY)
  if (days <= 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 7) return `${days} days ago`
  const weeks = Math.floor(days / 7)
  return weeks === 1 ? '1 week ago' : `${weeks} weeks ago`
}

export function daysWaiting(iso) {
  const days = Math.max(1, Math.floor((Date.now() - new Date(iso)) / DAY))
  return days === 1 ? '1 day' : `${days} days`
}

export function shortDate(iso) {
  return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
}

export function dateTime(iso) {
  const d = new Date(iso)
  const day = d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })
  const time = d.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' }).toUpperCase()
  return `${day}, ${time}`
}

export function dateTimeRange(iso, minutes = 60) {
  const end = new Date(new Date(iso).getTime() + minutes * 60000)
  const endTime = end.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' }).toUpperCase()
  return `${dateTime(iso)} to ${endTime}`
}

// A session length in minutes, e.g. 45 -> "45 min", 60 -> "1 hr", 90 -> "1 hr 30 min".
export function duration(minutes = 60) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (!hours) return `${rest} min`
  return rest ? `${hours} hr ${rest} min` : `${hours} hr`
}

export function clockTime(iso) {
  return new Date(iso).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' }).toUpperCase()
}

export function dayLabel(iso) {
  const date = new Date(iso)
  const today = new Date()
  const yesterday = new Date(today.getTime() - DAY)
  if (date.toDateString() === today.toDateString()) return 'Today'
  if (date.toDateString() === yesterday.toDateString()) return 'Yesterday'
  return date.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })
}

export function timeRemaining(iso) {
  const ms = new Date(iso) - Date.now()
  if (ms <= 0) return 'Window closed'
  const days = Math.floor(ms / DAY)
  const hours = Math.floor((ms % DAY) / 3600000)
  return `${days} day${days === 1 ? '' : 's'} ${String(hours).padStart(2, '0')} hrs remaining`
}
