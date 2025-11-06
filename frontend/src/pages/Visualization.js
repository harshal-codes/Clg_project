import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Shield, ArrowLeft } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { useNavigate } from 'react-router-dom';

const Visualization = () => {
  const navigate = useNavigate();
  const [networkData, setNetworkData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadNetworkData();
  }, []);

  const loadNetworkData = async () => {
    try {
      const data = await api.getNetworkActivity();
      setNetworkData(data.network_activity || []);
    } catch (error) {
      console.error('Failed to load network data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getThreatColor = (threat) => {
    switch (threat) {
      case 'malicious':
        return '#ef4444';
      case 'suspicious':
        return '#f59e0b';
      case 'benign':
      default:
        return '#10b981';
    }
  };

  const getSeveritySize = (bytesTransferred) => {
    return Math.max(8, Math.min(24, bytesTransferred / 2000));
  };

  return (
    <div className="min-h-screen bg-slate-900">
      <header className="bg-slate-800 border-b border-slate-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/dashboard')}
              className="text-slate-300"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <Shield className="w-8 h-8 text-purple-400" />
            <h1 className="text-2xl font-bold text-white">Network Activity Visualization</h1>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Card className="bg-slate-800 border-slate-700 mb-6">
          <CardHeader>
            <CardTitle className="text-white">Live Network Activity Map</CardTitle>
            <p className="text-slate-400 text-sm">
              Real-time visualization of network traffic. Blue = Benign, Orange = Suspicious, Red = Malicious
            </p>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-white text-center py-12">Loading network data...</div>
            ) : networkData.length === 0 ? (
              <div className="text-slate-400 text-center py-12">
                No network activity data available. Upload logs to visualize network traffic.
              </div>
            ) : (
              <div className="bg-slate-900 rounded-lg p-6" style={{ height: '600px' }}>
                <svg width="100%" height="100%" viewBox="0 0 1000 600">
                  {/* Grid background */}
                  <defs>
                    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#334155" strokeWidth="1" />
                    </pattern>
                  </defs>
                  <rect width="100%" height="100%" fill="url(#grid)" />

                  {/* Network nodes */}
                  {networkData.slice(0, 100).map((log, index) => {
                    const x = (Math.random() * 900) + 50;
                    const y = (Math.random() * 500) + 50;
                    const size = getSeveritySize(log.bytes_transferred);
                    const color = getThreatColor(log.ml_prediction);

                    return (
                      <g key={index}>
                        <circle
                          cx={x}
                          cy={y}
                          r={size}
                          fill={color}
                          opacity="0.7"
                          className="transition-all duration-300"
                        >
                          <animate
                            attributeName="opacity"
                            values="0.7;1;0.7"
                            dur="2s"
                            repeatCount="indefinite"
                          />
                        </circle>
                        <title>
                          {`${log.source_ip} → ${log.dest_ip}\n${log.protocol} - ${log.ml_prediction}\n${log.bytes_transferred} bytes`}
                        </title>
                      </g>
                    );
                  })}
                </svg>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Legend */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="pt-6">
              <div className="flex items-center gap-3">
                <div className="w-6 h-6 rounded-full bg-green-500"></div>
                <div>
                  <div className="text-white font-medium">Benign</div>
                  <div className="text-slate-400 text-sm">Normal traffic</div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="pt-6">
              <div className="flex items-center gap-3">
                <div className="w-6 h-6 rounded-full bg-orange-500"></div>
                <div>
                  <div className="text-white font-medium">Suspicious</div>
                  <div className="text-slate-400 text-sm">Potential threat</div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="pt-6">
              <div className="flex items-center gap-3">
                <div className="w-6 h-6 rounded-full bg-red-500"></div>
                <div>
                  <div className="text-white font-medium">Malicious</div>
                  <div className="text-slate-400 text-sm">Active threat</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
};

export default Visualization;
