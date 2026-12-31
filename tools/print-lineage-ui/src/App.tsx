import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Projects from './pages/Projects'
import ProjectDetail from './pages/ProjectDetail'
import Lineage from './pages/Lineage'
import Search from './pages/Search'
import PrintLog from './pages/PrintLog'

const NAV = [
  { to: '/projects', label: 'Projects' },
  { to: '/lineage', label: 'Lineage' },
  { to: '/search', label: 'Search' },
  { to: '/prints', label: 'Print Log' },
]

function Nav() {
  return (
    <nav className="bg-gray-900 text-white px-6 py-3 flex items-center gap-6">
      <span className="font-bold text-indigo-300 mr-4">print-lineage</span>
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          className={({ isActive }) =>
            `text-sm ${isActive ? 'text-white font-medium' : 'text-gray-400 hover:text-white'}`
          }
        >
          {n.label}
        </NavLink>
      ))}
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <Nav />
        <Routes>
          <Route path="/" element={<Projects />} />
          <Route path="/projects" element={<Projects />} />
          <Route path="/projects/:id" element={<ProjectDetail />} />
          <Route path="/lineage" element={<Lineage />} />
          <Route path="/lineage/:id" element={<Lineage />} />
          <Route path="/search" element={<Search />} />
          <Route path="/prints" element={<PrintLog />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}
