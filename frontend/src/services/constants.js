// Display metadata shared across pages.
export const STATUS_META = {
  date_passed: { label: 'Date passed', color: 'var(--passed)', tint: 'var(--passed-tint)' },
  urgent: { label: 'Urgent', color: 'var(--urgent)', tint: 'var(--urgent-tint)' },
  expiring_soon: { label: 'Expiring soon', color: 'var(--soon)', tint: 'var(--soon-tint)' },
  fresh: { label: 'Fresh', color: 'var(--fresh)', tint: 'var(--fresh-tint)' },
  no_date: { label: 'No date', color: 'var(--nodate)', tint: 'var(--nodate-tint)' },
}
export const STATUS_ORDER = ['date_passed', 'urgent', 'expiring_soon', 'fresh', 'no_date']
// Raw colours for charts (CSS variables do not resolve inside SVG fills in every browser).
export const STATUS_HEX = {
  date_passed: '#8a2d3b', urgent: '#e0472f', expiring_soon: '#d98a0b', fresh: '#1f9d55', no_date: '#7c8798',
}

export const DATE_TYPE_LABEL = { use_by: 'Use by', best_before: 'Best before', other: 'Labelled date' }
export const DATE_TYPE_HELP = {
  use_by: 'A safety-related date set by the maker. Follow it.',
  best_before: 'About quality, not safety. Food may be fine after it, but check it first.',
  other: 'A printed date such as EXP. Check the package wording.',
}
export const STORAGE_OPTIONS = ['Refrigerated', 'Frozen', 'Pantry', 'Room temperature']
export const FALLBACK_CATEGORIES = [
  'Dairy', 'Eggs', 'Produce', 'Meat & Fish', 'Bakery', 'Grains & Pasta',
  'Canned & Packaged', 'Snacks', 'Beverages', 'Sauces & Condiments', 'Frozen', 'Other',
]

export const REMINDER_DISCLAIMER =
  'Reminder groups are based only on the date printed on the package. They are not a food-safety check. ' +
  'Storage, handling and contamination also affect whether food is safe.'

// Short, general guidance. Written for the hackathon MVP - have it reviewed against an official
// source (for example the USDA FoodKeeper / foodsafety.gov) before any production use.
export const STORAGE_GUIDE = {
  general: [
    'Keep the fridge at or below 4 °C (40 °F) and the freezer at −18 °C (0 °F).',
    'Put chilled food away promptly after shopping and do not leave it out for long.',
    'Always follow the storage and "use within X days of opening" instructions on the package.',
  ],
  categories: {
    Dairy: 'Keep refrigerated in the original container. Close it properly after each use.',
    Eggs: 'Keep refrigerated in their carton, away from strong-smelling foods.',
    Produce: 'Many fruits and vegetables keep best in the fridge; some (like onions and potatoes) prefer a cool, dry place. Keep cut produce chilled.',
    'Meat & Fish': 'Keep raw meat and fish refrigerated on a bottom shelf, in a sealed container, away from ready-to-eat food. Freeze if not used soon.',
    Bakery: 'Keep bread in a cool, dry place or freeze slices for later. Warm, humid kitchens speed up mould.',
    'Grains & Pasta': 'Store dry goods in sealed containers in a cool, dry pantry.',
    'Canned & Packaged': 'Store unopened in a cool, dry place. Once opened, refrigerate leftovers in a covered container.',
    Snacks: 'Keep in a sealed pack or container in a cool, dry place.',
    Beverages: 'Unopened drinks can usually go in the pantry; refrigerate after opening if the label says so.',
    'Sauces & Condiments': 'Check the label - many need refrigeration after opening.',
    Frozen: 'Keep frozen until needed. Do not refreeze food that has fully thawed unless the package says it is fine.',
    Other: 'Follow the storage instructions printed on the package.',
  },
  locations: {
    Refrigerated: 'Best for dairy, eggs, raw meat and fish, cut produce and opened sauces.',
    Frozen: 'Good for extending the life of bread, meat, fish and cooked leftovers.',
    Pantry: 'For dry goods, canned food and unopened packaged items - cool, dry and out of direct sun.',
    'Room temperature': 'Only for foods the package says do not need chilling, such as whole fruit or bread for a short time.',
  },
}

export const todayISO = () => {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export const formatDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : 'No date'

export const daysText = (n) => {
  if (n === null || n === undefined) return 'No date'
  if (n < 0) return `${-n} day${n === -1 ? '' : 's'} ago`
  if (n === 0) return 'Today'
  if (n === 1) return 'Tomorrow'
  return `In ${n} days`
}
