import { useState } from 'react'
import FileExplorer from './components/FileExplorer'
import CodeEditor from './components/CodeEditor'
import Terminal from './components/Terminal'
import StatusBar from './components/StatusBar'
import TopBar from './components/TopBar'

function App() {
  const [activeFile, setActiveFile] = useState<string | null>(null)
  const [terminalVisible, setTerminalVisible] = useState(true)

  return (
    <div className="h-screen w-screen bg-warp-dark-950 text-warp-dark-100 flex flex-col overflow-hidden">
      {/* Top Bar */}
      <TopBar />
      
      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* File Explorer (Left Panel) */}
        <div className="w-64 bg-warp-dark-900 border-r border-warp-dark-700">
          <FileExplorer onFileSelect={setActiveFile} />
        </div>
        
        {/* Editor Area (Center) */}
        <div className="flex-1 flex flex-col">
          <div className="flex-1">
            <CodeEditor activeFile={activeFile} />
          </div>
          
          {/* Terminal (Bottom Panel) */}
          {terminalVisible && (
            <div className="h-64 bg-warp-dark-900 border-t border-warp-dark-700">
              <Terminal onClose={() => setTerminalVisible(false)} />
            </div>
          )}
        </div>
        
        {/* Right Panel (Optional - for logs, AI status, etc.) */}
        <div className="w-80 bg-warp-dark-900 border-l border-warp-dark-700">
          <div className="p-4">
            <h3 className="text-sm font-semibold text-warp-dark-300 mb-3">AI Assistants</h3>
            <div className="space-y-2">
              <div className="flex items-center space-x-2 p-2 bg-warp-dark-800 rounded">
                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                <span className="text-sm">Frontend AI</span>
              </div>
              <div className="flex items-center space-x-2 p-2 bg-warp-dark-800 rounded">
                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                <span className="text-sm">Backend AI</span>
              </div>
              <div className="flex items-center space-x-2 p-2 bg-warp-dark-800 rounded">
                <div className="w-2 h-2 bg-yellow-500 rounded-full"></div>
                <span className="text-sm">DevOps AI</span>
              </div>
            </div>
            
            <h3 className="text-sm font-semibold text-warp-dark-300 mt-6 mb-3">Recent Activity</h3>
            <div className="space-y-1 text-xs text-warp-dark-400">
              <div>Created src/components/Header.tsx</div>
              <div>Updated package.json</div>
              <div>Tests passed (15/15)</div>
            </div>
          </div>
        </div>
      </div>
      
      {/* Status Bar */}
      <StatusBar terminalVisible={terminalVisible} onToggleTerminal={() => setTerminalVisible(!terminalVisible)} />
    </div>
  )
}

export default App
