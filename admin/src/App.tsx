import { useState } from 'react'
import { Users, Server, Cpu, Database, Activity, Brain, Monitor } from 'lucide-react'
import AIProviderDashboard from './components/AIProviderDashboard'
import SystemMonitoring from './components/SystemMonitoring'

function App() {
  const [activeView, setActiveView] = useState<'dashboard' | 'ai-providers' | 'monitoring'>('dashboard')
  const [stats] = useState({
    totalUsers: 42,
    activeProjects: 128,
    runningCodespaces: 37,
    aiTasksToday: 1247,
    systemLoad: 68,
    memoryUsage: 74
  })

  const [recentActivities] = useState([
    { id: 1, type: 'user_login', message: 'utkarsh logged in', timestamp: '2 minutes ago' },
    { id: 2, type: 'project_created', message: 'New project "E-commerce App" created', timestamp: '5 minutes ago' },
    { id: 3, type: 'ai_task_completed', message: 'Frontend AI completed component generation', timestamp: '8 minutes ago' },
    { id: 4, type: 'codespace_started', message: 'Codespace cs-abc123 started', timestamp: '12 minutes ago' },
    { id: 5, type: 'system_alert', message: 'High memory usage detected on server-02', timestamp: '15 minutes ago' }
  ])

  const [aiModels] = useState([
    { id: 'frontend-ai-001', name: 'Frontend AI Specialist', status: 'active', load: 25, tasksCompleted: 142 },
    { id: 'backend-ai-001', name: 'Backend AI Specialist', status: 'active', load: 67, tasksCompleted: 89 },
    { id: 'devops-ai-001', name: 'DevOps AI Specialist', status: 'idle', load: 5, tasksCompleted: 34 },
    { id: 'coordinator-ai-001', name: 'AI Coordinator', status: 'active', load: 43, tasksCompleted: 78 }
  ])

  const navigationItems = [
    { id: 'dashboard', label: 'Dashboard', icon: Server },
    { id: 'ai-providers', label: 'AI Providers', icon: Brain },
    { id: 'monitoring', label: 'System Monitoring', icon: Monitor }
  ]

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow border-b border-gray-200">
        <div className="px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-lg">V</span>
              </div>
              <div>
                <h1 className="text-xl font-semibold text-gray-900">Vedx AI IDE</h1>
                <p className="text-sm text-gray-500">Admin Dashboard</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                <span className="text-sm text-gray-600">System Healthy</span>
              </div>
            </div>
          </div>
          
          {/* Navigation */}
          <div className="mt-4 border-t border-gray-200 pt-4">
            <nav className="flex space-x-8">
              {navigationItems.map((item) => {
                const Icon = item.icon
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveView(item.id as 'dashboard' | 'ai-providers' | 'monitoring')}
                    className={`flex items-center px-3 py-2 text-sm font-medium rounded-md ${
                      activeView === item.id
                        ? 'bg-blue-100 text-blue-700'
                        : 'text-gray-500 hover:text-gray-700'
                    }`}
                  >
                    <Icon className="w-4 h-4 mr-2" />
                    {item.label}
                  </button>
                )
              })}
            </nav>
          </div>
        </div>
      </header>

      <div className="p-6">
        {/* Conditional Content Based on Active View */}
        {activeView === 'dashboard' && (
          <div className="space-y-6">
            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-6">
          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Users className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Users</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.totalUsers}</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Server className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Active Projects</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.activeProjects}</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Database className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Running Codespaces</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.runningCodespaces}</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Activity className="h-8 w-8 text-orange-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">AI Tasks Today</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.aiTasksToday}</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Cpu className="h-8 w-8 text-red-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">System Load</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.systemLoad}%</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Database className="h-8 w-8 text-indigo-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Memory Usage</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.memoryUsage}%</p>
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* AI Models Status */}
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">AI Models Status</h3>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {aiModels.map((model) => (
                  <div key={model.id} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                    <div className="flex items-center space-x-3">
                      <div className={`w-3 h-3 rounded-full ${
                        model.status === 'active' ? 'bg-green-500' :
                        model.status === 'idle' ? 'bg-yellow-500' : 'bg-red-500'
                      }`}></div>
                      <div>
                        <p className="font-medium text-gray-900">{model.name}</p>
                        <p className="text-sm text-gray-500">{model.tasksCompleted} tasks completed</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-lg font-semibold text-gray-900">{model.load}%</p>
                      <p className="text-sm text-gray-500">Load</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Recent Activities */}
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">Recent Activities</h3>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {recentActivities.map((activity) => (
                  <div key={activity.id} className="flex items-start space-x-3">
                    <div className={`w-2 h-2 rounded-full mt-2 ${
                      activity.type === 'system_alert' ? 'bg-red-500' :
                      activity.type === 'ai_task_completed' ? 'bg-green-500' :
                      'bg-blue-500'
                    }`}></div>
                    <div className="flex-1">
                      <p className="text-sm text-gray-900">{activity.message}</p>
                      <p className="text-xs text-gray-500">{activity.timestamp}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* System Health */}
        <div className="bg-white rounded-lg shadow">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">System Health</h3>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-500">CPU Usage</span>
                  <span className="text-sm font-semibold text-gray-900">{stats.systemLoad}%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full" 
                    style={{ width: `${stats.systemLoad}%` }}
                  ></div>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-500">Memory Usage</span>
                  <span className="text-sm font-semibold text-gray-900">{stats.memoryUsage}%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-green-600 h-2 rounded-full" 
                    style={{ width: `${stats.memoryUsage}%` }}
                  ></div>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-500">Disk Usage</span>
                  <span className="text-sm font-semibold text-gray-900">45%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-purple-600 h-2 rounded-full" style={{ width: '45%' }}></div>
                </div>
              </div>
            </div>
          </div>
            </div>
          </div>
        </div>
        )}

        {activeView === 'ai-providers' && <AIProviderDashboard />}
        
        {activeView === 'monitoring' && <SystemMonitoring />}
      </div>
    </div>
  )
}

export default App
