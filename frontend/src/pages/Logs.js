import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Shield, ArrowLeft, Filter } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/ui/badge';

const Logs = () => {
  const navigate = useNavigate();
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState(null);

  useEffect(() => {
    loadLogs();
  }, [filter]);

  const loadLogs = async () => {
    try {
      const data = await api.getLogs(100, filter);
      setLogs(data);
    } catch (error) {
      console.error('Failed to load logs:', error);
    } finally {
      setLoading(false);
    }
  };

  const getThreatBadge = (threat) => {
    const variants = {
      benign: 'default',
      suspicious: 'warning',
      malicious: 'destructive'
    };
    const colors = {
      benign: 'bg-green-500/20 text-green-400 border-green-500/30',
      suspicious: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
      malicious: 'bg-red-500/20 text-red-400 border-red-500/30'
    };
    return (
      <Badge className={colors[threat] || 'bg-gray-500/20 text-gray-400'}>
        {threat}
      </Badge>
    );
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
            <h1 className="text-2xl font-bold text-white">Log Analysis</h1>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-6 flex gap-2">
          <Button
            variant={filter === null ? 'default' : 'outline'}
            onClick={() => setFilter(null)}
            className={filter === null ? 'bg-purple-600' : 'bg-slate-700 border-slate-600 text-white'}
          >
            All
          </Button>
          <Button
            variant={filter === 'malicious' ? 'default' : 'outline'}
            onClick={() => setFilter('malicious')}
            className={filter === 'malicious' ? 'bg-red-600' : 'bg-slate-700 border-slate-600 text-white'}
          >
            Malicious
          </Button>
          <Button
            variant={filter === 'suspicious' ? 'default' : 'outline'}
            onClick={() => setFilter('suspicious')}
            className={filter === 'suspicious' ? 'bg-orange-600' : 'bg-slate-700 border-slate-600 text-white'}
          >
            Suspicious
          </Button>
          <Button
            variant={filter === 'benign' ? 'default' : 'outline'}
            onClick={() => setFilter('benign')}
            className={filter === 'benign' ? 'bg-green-600' : 'bg-slate-700 border-slate-600 text-white'}
          >
            Benign
          </Button>
        </div>

        {loading ? (
          <div className="text-white text-center py-8">Loading logs...</div>
        ) : (
          <div className="space-y-4">
            {logs.map((log) => (
              <Card key={log.id} className="bg-slate-800 border-slate-700">
                <CardContent className="pt-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Source IP</div>
                      <div className="text-white font-medium">{log.source_ip}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Destination IP</div>
                      <div className="text-white font-medium">{log.dest_ip}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Protocol</div>
                      <div className="text-white font-medium">{log.protocol}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">ML Prediction</div>
                      <div>{getThreatBadge(log.ml_prediction)}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Action</div>
                      <div className="text-white font-medium">{log.action}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Bytes Transferred</div>
                      <div className="text-white font-medium">{log.bytes_transferred?.toLocaleString()}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Confidence</div>
                      <div className="text-white font-medium">{log.confidence ? `${(log.confidence * 100).toFixed(1)}%` : 'N/A'}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Log Type</div>
                      <div className="text-white font-medium">{log.log_type}</div>
                    </div>
                  </div>
                  <div className="mt-4 pt-4 border-t border-slate-700">
                    <div className="text-sm text-slate-400 mb-1">User Agent</div>
                    <div className="text-white text-sm">{log.user_agent}</div>
                  </div>
                </CardContent>
              </Card>
            ))}
            {logs.length === 0 && (
              <div className="text-center text-slate-400 py-12">
                No logs found. Upload a CSV file to get started.
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
};

export default Logs;