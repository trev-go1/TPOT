import { NavLink } from 'react-router-dom'

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: '\u{1F4CA}' },
  { to: '/traces', label: 'Trace Explorer', icon: '\u{1F50D}' },
  { to: '/optimization', label: 'Optimization Runs', icon: '\u{26A1}' },
  { to: '/sweep', label: 'Model Sweep', icon: '\u{1F9EA}' },
  { to: '/judge-tdd', label: 'Judge TDD', icon: '\u{1F9D1}\u200D\u2696\uFE0F' },
  { to: '/costs', label: 'Costs', icon: '\u{1F4B0}' },
  { to: '/settings', label: 'Settings', icon: '\u2699\uFE0F' },
]

export function Sidebar() {
  return (
    <nav className="flex w-56 flex-col bg-slate-900 text-slate-300">
      <div className="flex h-14 items-center px-4">
        <span className="text-lg font-bold text-white">TPOT</span>
      </div>
      <div className="flex-1 space-y-1 px-2 py-4">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-300 hover:bg-slate-800 hover:text-white'
              }`
            }
          >
            <span className="text-base">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </div>
    </nav>
  )
}
