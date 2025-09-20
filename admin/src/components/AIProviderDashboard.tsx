import React, { useState, useEffect } from 'react';
import { 
  Server, 
  Activity, 
  DollarSign, 
  Clock, 
  CheckCircle, 
  AlertCircle, 
  XCircle,
  Settings,
  Play,
  Pause,
  RefreshCw
} from 'lucide-react';

interface Provider {
  provider_type: string;
  name: string;
  status: string;
  enabled: boolean;
  priority: number;
  health_status: string;
  total_requests: number;
  successful_requests: number;
  average_response_time: number;
  total_cost: number;
  last_check: string | null;
  consecutive_failures: number;
}

interface Model {
  name: string;
  provider: string;
  capabilities: string[];
  cost_per_1k_tokens: number;
  max_tokens: number;
  context_window: number;
  speed_score: number;
  quality_score: number;
  availability_score: number;
}

interface AIStats {
  overview: {
    total_providers: number;
    active_providers: number;
    total_models: number;
    total_requests: number;
    total_cost: number;
    average_response_time: number;
    success_rate: number;
  };
  health_summary: {
    healthy: number;
    degraded: number;
    unhealthy: number;
  };
}

const AIProviderDashboard: React.FC = () => {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [stats, setStats] = useState<AIStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'overview' | 'providers' | 'models'>('overview');

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000); // Refresh every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      // Mock data for now - replace with actual API calls
      const mockProviders: Provider[] = [
        {
          provider_type: 'openai',
          name: 'OpenAI GPT',
          status: 'active',
          enabled: true,
          priority: 9,
          health_status: 'healthy',
          total_requests: 1247,
          successful_requests: 1235,
          average_response_time: 1.2,
          total_cost: 15.67,
          last_check: new Date().toISOString(),
          consecutive_failures: 0
        },
        {
          provider_type: 'anthropic',
          name: 'Anthropic Claude',
          status: 'active',
          enabled: true,
          priority: 8,
          health_status: 'healthy',
          total_requests: 892,
          successful_requests: 889,
          average_response_time: 0.9,
          total_cost: 8.34,
          last_check: new Date().toISOString(),
          consecutive_failures: 0
        },
        {
          provider_type: 'local_ollama',
          name: 'Local Ollama',
          status: 'active',
          enabled: true,
          priority: 6,
          health_status: 'degraded',
          total_requests: 234,
          successful_requests: 220,
          average_response_time: 3.4,
          total_cost: 0.00,
          last_check: new Date().toISOString(),
          consecutive_failures: 1
        }
      ];

      const mockModels: Model[] = [
        {
          name: 'gpt-4',
          provider: 'openai',
          capabilities: ['text_generation', 'code_generation', 'reasoning'],
          cost_per_1k_tokens: 0.03,
          max_tokens: 8192,
          context_window: 8192,
          speed_score: 7,
          quality_score: 10,
          availability_score: 9
        },
        {
          name: 'claude-3-sonnet',
          provider: 'anthropic',
          capabilities: ['text_generation', 'code_generation'],
          cost_per_1k_tokens: 0.003,
          max_tokens: 4096,
          context_window: 200000,
          speed_score: 8,
          quality_score: 9,
          availability_score: 9
        }
      ];

      const mockStats: AIStats = {
        overview: {
          total_providers: 3,
          active_providers: 3,
          total_models: 5,
          total_requests: 2373,
          total_cost: 24.01,
          average_response_time: 1.5,
          success_rate: 0.987
        },
        health_summary: {
          healthy: 2,
          degraded: 1,
          unhealthy: 0
        }
      };

      setProviders(mockProviders);
      setModels(mockModels);
      setStats(mockStats);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch AI provider data:', error);
      setLoading(false);
    }
  };

  const getHealthIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircle className="w-5 h-5 text-green-500" />;
      case 'degraded':
        return <AlertCircle className="w-5 h-5 text-yellow-500" />;
      case 'unhealthy':
        return <XCircle className="w-5 h-5 text-red-500" />;
      default:
        return <AlertCircle className="w-5 h-5 text-gray-500" />;
    }
  };

  const getSuccessRate = (provider: Provider) => {
    return provider.total_requests > 0 
      ? ((provider.successful_requests / provider.total_requests) * 100).toFixed(1)
      : '0.0';
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
        <span className="ml-2 text-gray-600">Loading AI provider data...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">AI Provider Management</h2>
          <p className="text-gray-600">Monitor and manage multi-AI provider system</p>
        </div>
        <button 
          onClick={fetchData}
          className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          <RefreshCw className="w-4 h-4 mr-2" />
          Refresh
        </button>
      </div>

      {/* Stats Overview */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Server className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Active Providers</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {stats.overview.active_providers}/{stats.overview.total_providers}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Activity className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Success Rate</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {(stats.overview.success_rate * 100).toFixed(1)}%
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <DollarSign className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Cost</p>
                <p className="text-2xl font-semibold text-gray-900">
                  ${stats.overview.total_cost.toFixed(2)}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow">
            <div className="flex items-center">
              <Clock className="h-8 w-8 text-orange-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Avg Response</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {stats.overview.average_response_time.toFixed(1)}s
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-8">
          {['overview', 'providers', 'models'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab as any)}
              className={`py-2 px-1 border-b-2 font-medium text-sm capitalize ${
                activeTab === tab
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              {tab}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && stats && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Health Summary */}
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">Provider Health</h3>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <CheckCircle className="w-5 h-5 text-green-500 mr-2" />
                    <span className="text-gray-700">Healthy</span>
                  </div>
                  <span className="font-semibold text-gray-900">{stats.health_summary.healthy}</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <AlertCircle className="w-5 h-5 text-yellow-500 mr-2" />
                    <span className="text-gray-700">Degraded</span>
                  </div>
                  <span className="font-semibold text-gray-900">{stats.health_summary.degraded}</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <XCircle className="w-5 h-5 text-red-500 mr-2" />
                    <span className="text-gray-700">Unhealthy</span>
                  </div>
                  <span className="font-semibold text-gray-900">{stats.health_summary.unhealthy}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Request Statistics */}
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">Request Statistics</h3>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-gray-700">Total Requests</span>
                  <span className="font-semibold text-gray-900">{stats.overview.total_requests.toLocaleString()}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-700">Available Models</span>
                  <span className="font-semibold text-gray-900">{stats.overview.total_models}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-700">Average Response Time</span>
                  <span className="font-semibold text-gray-900">{stats.overview.average_response_time.toFixed(2)}s</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'providers' && (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">AI Providers</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Provider
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Health
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Requests
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Success Rate
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Cost
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {providers.map((provider) => (
                  <tr key={provider.provider_type}>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div>
                          <div className="text-sm font-medium text-gray-900">{provider.name}</div>
                          <div className="text-sm text-gray-500">{provider.provider_type}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        {getHealthIcon(provider.health_status)}
                        <span className="ml-2 text-sm text-gray-900 capitalize">
                          {provider.health_status}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {provider.total_requests.toLocaleString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {getSuccessRate(provider)}%
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      ${provider.total_cost.toFixed(2)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <div className="flex space-x-2">
                        <button className="text-blue-600 hover:text-blue-900">
                          <Settings className="w-4 h-4" />
                        </button>
                        {provider.enabled ? (
                          <button className="text-orange-600 hover:text-orange-900">
                            <Pause className="w-4 h-4" />
                          </button>
                        ) : (
                          <button className="text-green-600 hover:text-green-900">
                            <Play className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeTab === 'models' && (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">Available Models</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Model
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Provider
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Cost/1K Tokens
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Quality Score
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Speed Score
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Capabilities
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {models.map((model) => (
                  <tr key={model.name}>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm font-medium text-gray-900">{model.name}</div>
                      <div className="text-sm text-gray-500">{model.max_tokens.toLocaleString()} max tokens</div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 capitalize">
                      {model.provider}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      ${model.cost_per_1k_tokens.toFixed(3)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                          <div 
                            className="bg-blue-600 h-2 rounded-full" 
                            style={{ width: `${model.quality_score * 10}%` }}
                          ></div>
                        </div>
                        <span className="text-sm text-gray-900">{model.quality_score}/10</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                          <div 
                            className="bg-green-600 h-2 rounded-full" 
                            style={{ width: `${model.speed_score * 10}%` }}
                          ></div>
                        </div>
                        <span className="text-sm text-gray-900">{model.speed_score}/10</span>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex flex-wrap gap-1">
                        {model.capabilities.map((cap) => (
                          <span 
                            key={cap}
                            className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
                          >
                            {cap.replace('_', ' ')}
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default AIProviderDashboard;
