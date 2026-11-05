import { AcademicLevel, PrimaryCategory } from '@/constants/enums'

export const levelLabel = (user) => AcademicLevel[user.profile.academic_level] ?? user.profile.academic_level

export const primaryNeedLabel = (user) => {
  const primary = user.profile.needs.find((n) => n.is_primary) ?? user.profile.needs[0]
  return primary ? PrimaryCategory[primary.primary] : ''
}

export const secondaryNeedNames = (user) =>
  user.profile.needs.filter((n) => n.primary !== 'OTHER').map((n) => n.name)

export const needsSummary = (user) => [primaryNeedLabel(user), ...secondaryNeedNames(user)].filter(Boolean)
