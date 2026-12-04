// ExpiryEye mark: an eye whose iris is a leaf - "watching" food so it does not go to waste.
export default function Logo({ size = 36, withWord = true }) {
  return (
    <span className="logo">
      <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
        <rect width="64" height="64" rx="16" fill="#1f9d55" />
        <path d="M8 33C15 20 24 14 32 14s17 6 24 19c-7 13-16 19-24 19S15 46 8 33Z" fill="#fff" />
        <circle cx="32" cy="33" r="11" fill="#14213d" />
        <path d="M32 24c6 0 10 4 10 9-6 0-10-4-10-9Z" fill="#7bd88f" />
        <path d="M32 24c-4 3-6 6-6 9" stroke="#fff" strokeWidth="2" strokeLinecap="round" fill="none" />
        <path d="M4 33h6M54 33h6" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
      </svg>
      {withWord && <span className="logo-word">ExpiryEye</span>}
    </span>
  )
}
