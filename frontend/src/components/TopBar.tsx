import { useState } from 'react'
import { ChevronDownIcon, Cog6ToothIcon, UserCircleIcon } from '@heroicons/react/24/outline'

const TopBar = () => {
  const [activeProject] = useState('school-management-app')

  return (
    <div className="h-12 bg-warp-dark-900 border-b border-warp-dark-700 flex items-center justify-between px-4">
      {/* Left: Logo and Project */}
      <div className="flex items-center space-x-4">
        <div className="flex items-center space-x-2">
          <div className="w-6 h-6 bg-blue-500 rounded flex items-center justify-center">
            <span className="text-xs font-bold text-white">V</span>
          </div>
          <span className="font-semibold text-warp-dark-200">Vedx IDE</span>
        </div>
        
        <div className="w-px h-6 bg-warp-dark-700"></div>
        
        <div className="flex items-center space-x-2">
          <span className="text-sm text-warp-dark-300">Project:</span>
          <button className="flex items-center space-x-1 px-2 py-1 rounded text-sm text-warp-dark-100 hover:bg-warp-dark-800">
            <span>{activeProject}</span>
            <ChevronDownIcon className="w-3 h-3" />
          </button>
        </div>
      </div>
      
      {/* Center: Breadcrumb */}
      <div className="flex items-center space-x-1 text-xs text-warp-dark-400">
        <span>src</span>
        <span>/</span>
        <span>components</span>
        <span>/</span>
        <span className="text-warp-dark-200">App.tsx</span>
      </div>
      
      {/* Right: User and Settings */}
      <div className="flex items-center space-x-2">
        <button className="p-1.5 rounded hover:bg-warp-dark-800">
          <Cog6ToothIcon className="w-5 h-5 text-warp-dark-400" />
        </button>
        <button className="p-1.5 rounded hover:bg-warp-dark-800">
          <UserCircleIcon className="w-5 h-5 text-warp-dark-400" />
        </button>
        <div className="w-px h-6 bg-warp-dark-700"></div>
        <div className="text-xs">
          <div className="text-warp-dark-300">Utkarsh</div>
        </div>
      </div>
    </div>
  )
}

export default TopBar
