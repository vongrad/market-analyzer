import { NavLink } from "react-router-dom";

const links = [
  { to: "/", label: "Dashboard" },
  { to: "/watchlist", label: "Watchlist" },
  { to: "/earnings", label: "Earnings" },
  { to: "/alerts", label: "Alerts" },
];

export default function Navbar() {
  return (
    <nav className="bg-gray-900 border-b border-gray-800 px-4 py-3">
      <div className="container mx-auto flex items-center gap-6">
        <span className="font-semibold text-green-400 tracking-tight">
          Market Analyzer
        </span>
        <div className="flex gap-4">
          {links.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `text-sm transition-colors ${
                  isActive ? "text-white font-medium" : "text-gray-400 hover:text-gray-200"
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </div>
      </div>
    </nav>
  );
}
