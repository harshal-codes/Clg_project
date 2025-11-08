import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Shield, ArrowLeft, CheckCircle, XCircle } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/ui/badge';
import { Textarea } from '../components/ui/textarea';
import { Label } from '../components/ui/label';

const Alerts = () => {
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [feedback, setFeedback] = useState('');
  const [comment, setComment] = useState('');

  useEffect(() => {
    loadAlerts();
  }, []);

  const loadAlerts = async () => {
    try {
      const data = await api.getAlerts();
      setAlerts(data);
    } catch (error) {
      console.error('Failed to load alerts:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (alertId, feedbackType) => {
    try {
      await api.updateAlertFeedback(alertId, feedbackType, comment);
      alert('Feedback submitted successfully');
      setSelectedAlert(null);
      setComment('');
      loadAlerts();
    } catch (error) {
      alert('Failed to submit feedback: ' + error.message);
    }
  };

  const getSeverityBadge = (severity) => {
    const colors = {
      high: 'bg-red-500/20 text-red-400 border-red-500/30',
      medium: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
      low: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30'
    };
    return (
      <Badge className={colors[severity] || 'bg-gray-500/20 text-gray-400'}>
        {severity}
      </Badge>
    );
  };

  const getStatusBadge = (status) => {
    const statusText = status || 'unknown';
    const colors = {
      active: 'bg-red-500/20 text-red-400 border-red-500/30',
      resolved: 'bg-green-500/20 text-green-400 border-green-500/30',
      false_positive: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
      unknown: 'bg-gray-500/20 text-gray-400 border-gray-500/30'
    };
    
    // Convert snake_case to Title Case and handle undefined status
    const displayText = statusText
      .toString()
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
      
    return (
      <Badge className={colors[statusText] || colors.unknown}>
        {displayText}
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
            <h1 className="text-2xl font-bold text-white">Threat Alerts</h1>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="text-white text-center py-8">Loading alerts...</div>
        ) : (
          <div className="space-y-4">
            {alerts.map((alert) => (
              <Card key={alert.id} className="bg-slate-800 border-slate-700">
                <CardHeader>
                  <div className="flex justify-between items-start">
                    <div>
                      <CardTitle className="text-white mb-2">{alert.description}</CardTitle>
                      <div className="flex gap-2">
                        {getSeverityBadge(alert.severity)}
                        {getStatusBadge(alert.status)}
                      </div>
                    </div>
                    {alert.status === 'active' && (
                      <Button
                        size="sm"
                        onClick={() => setSelectedAlert(alert.id === selectedAlert ? null : alert.id)}
                        className="bg-purple-600 hover:bg-purple-700"
                      >
                        Provide Feedback
                      </Button>
                    )}
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Source IP</div>
                      <div className="text-white font-medium">{alert.source_ip}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Destination IP</div>
                      <div className="text-white font-medium">{alert.dest_ip}</div>
                    </div>
                    <div>
                      <div className="text-sm text-slate-400 mb-1">Detected At</div>
                      <div className="text-white font-medium">
                        {new Date(alert.detected_at).toLocaleString()}
                      </div>
                    </div>
                  </div>

                  {alert.analyst_feedback && (
                    <div className="mt-4 pt-4 border-t border-slate-700">
                      <div className="text-sm text-slate-400 mb-1">Analyst Feedback</div>
                      <div className="text-white mb-2">{alert.analyst_feedback}</div>
                      {alert.analyst_comment && (
                        <div className="text-slate-300 text-sm italic">"{alert.analyst_comment}"</div>
                      )}
                    </div>
                  )}

                  {selectedAlert === alert.id && (
                    <div className="mt-4 pt-4 border-t border-slate-700 space-y-4">
                      <div>
                        <Label className="text-slate-300 mb-2 block">Feedback Type</Label>
                        <div className="flex gap-2 flex-wrap">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleFeedback(alert.id, 'true_positive')}
                            className="bg-green-600 hover:bg-green-700 text-white border-green-500"
                          >
                            <CheckCircle className="w-4 h-4 mr-2" />
                            True Positive
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleFeedback(alert.id, 'false_positive')}
                            className="bg-red-600 hover:bg-red-700 text-white border-red-500"
                          >
                            <XCircle className="w-4 h-4 mr-2" />
                            False Positive
                          </Button>
                        </div>
                      </div>
                      <div>
                        <Label htmlFor="comment" className="text-slate-300">Comment (Optional)</Label>
                        <Textarea
                          id="comment"
                          placeholder="Add your analysis notes..."
                          value={comment}
                          onChange={(e) => setComment(e.target.value)}
                          className="bg-slate-700/50 border-slate-600 text-white mt-2"
                          rows={3}
                        />
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
            {alerts.length === 0 && (
              <div className="text-center text-slate-400 py-12">
                No alerts found. Upload logs to generate threat alerts.
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
};

export default Alerts;