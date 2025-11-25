import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import { Key, User, CreditCard, Settings as SettingsIcon, Copy, RefreshCw, Eye, EyeOff } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const Settings = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);
  const [usage, setUsage] = useState(null);
  const [showApiKey, setShowApiKey] = useState(false);
  const [regenerating, setRegenerating] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) {
      navigate('/login');
      return;
    }
    fetchData();
  }, [navigate]);

  const fetchData = async () => {
    try {
      const token = localStorage.getItem('token');
      const config = { headers: { Authorization: `Bearer ${token}` } };

      const [userRes, usageRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/auth/me`, config),
        axios.get(`${BACKEND_URL}/api/subscriptions/usage`, config)
      ]);

      setUser(userRes.data);
      setUsage(usageRes.data);
    } catch (error) {
      toast.error('Failed to load settings');
      console.error('Fetch settings error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyApiKey = () => {
    if (user?.api_key) {
      navigator.clipboard.writeText(user.api_key);
      toast.success('API key copied to clipboard');
    }
  };

  const handleRegenerateApiKey = async () => {
    if (!confirm('Are you sure? This will invalidate your current API key and break any existing integrations.')) {
      return;
    }

    setRegenerating(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${BACKEND_URL}/api/auth/regenerate-api-key`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      setUser(response.data.user);
      toast.success('API key regenerated successfully');
    } catch (error) {
      toast.error('Failed to regenerate API key');
      console.error('Regenerate API key error:', error);
    } finally {
      setRegenerating(false);
    }
  };

  const handleCancelSubscription = async () => {
    if (!confirm('Are you sure you want to cancel your subscription? You will lose access to premium features.')) {
      return;
    }

    try {
      const token = localStorage.getItem('token');
      await axios.post(
        `${BACKEND_URL}/api/subscriptions/cancel`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      toast.success('Subscription cancelled successfully');
      fetchData();
    } catch (error) {
      toast.error('Failed to cancel subscription');
      console.error('Cancel subscription error:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading settings...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
          <p className="text-gray-600 mt-2">Manage your account and API access</p>
        </div>

        <Tabs defaultValue="account" className="space-y-4">
          <TabsList>
            <TabsTrigger value="account">
              <User className="h-4 w-4 mr-2" />
              Account
            </TabsTrigger>
            <TabsTrigger value="api">
              <Key className="h-4 w-4 mr-2" />
              API Keys
            </TabsTrigger>
            <TabsTrigger value="subscription">
              <CreditCard className="h-4 w-4 mr-2" />
              Subscription
            </TabsTrigger>
          </TabsList>

          {/* Account Tab */}
          <TabsContent value="account">
            <Card>
              <CardHeader>
                <CardTitle>Account Information</CardTitle>
                <CardDescription>Your account details and role</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>Email</Label>
                  <Input value={user?.email || ''} disabled />
                </div>
                
                <div className="space-y-2">
                  <Label>Role</Label>
                  <div>
                    <Badge variant={user?.role === 'superadmin' ? 'destructive' : user?.role === 'admin' ? 'default' : 'secondary'}>
                      {user?.role}
                    </Badge>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label>Account Created</Label>
                  <Input value={new Date(user?.created_at).toLocaleDateString()} disabled />
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* API Keys Tab */}
          <TabsContent value="api">
            <Card>
              <CardHeader>
                <CardTitle>API Access</CardTitle>
                <CardDescription>
                  Use your API key to access the platform programmatically
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="space-y-2">
                  <Label>API Key</Label>
                  <div className="flex gap-2">
                    <div className="relative flex-1">
                      <Input
                        type={showApiKey ? 'text' : 'password'}
                        value={user?.api_key || ''}
                        readOnly
                        className="pr-10"
                      />
                      <button
                        onClick={() => setShowApiKey(!showApiKey)}
                        className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                      >
                        {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                    </div>
                    <Button variant="outline" onClick={handleCopyApiKey}>
                      <Copy className="h-4 w-4 mr-2" />
                      Copy
                    </Button>
                    <Button 
                      variant="outline" 
                      onClick={handleRegenerateApiKey}
                      disabled={regenerating}
                    >
                      <RefreshCw className={`h-4 w-4 mr-2 ${regenerating ? 'animate-spin' : ''}`} />
                      {regenerating ? 'Regenerating...' : 'Regenerate'}
                    </Button>
                  </div>
                  <p className="text-sm text-gray-500">
                    Keep your API key secret. Don't share it in publicly accessible areas.
                  </p>
                </div>

                <div className="border-t pt-6">
                  <h3 className="font-semibold mb-4">API Documentation</h3>
                  <p className="text-sm text-gray-600 mb-4">
                    Use the API to create products, manage stores, and generate AI content programmatically.
                  </p>
                  <Button variant="outline" onClick={() => window.open(`${BACKEND_URL}/api/docs`, '_blank')}>
                    View API Documentation
                  </Button>
                </div>

                <div className="border-t pt-6">
                  <h3 className="font-semibold mb-4">Example Usage</h3>
                  <div className="bg-gray-900 text-gray-100 p-4 rounded-md text-sm overflow-x-auto">
                    <pre>{`curl -X POST "${BACKEND_URL}/api/v1/products" \\
  -H "X-API-Key: ${user?.api_key || 'your-api-key'}" \\
  -H "Content-Type: application/json" \\
  -d '{
    "title": "Product Name",
    "price": 29.99,
    "type": "physical"
  }'`}</pre>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Subscription Tab */}
          <TabsContent value="subscription">
            <Card>
              <CardHeader>
                <CardTitle>Current Subscription</CardTitle>
                <CardDescription>Manage your subscription and usage</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Plan</Label>
                    <div>
                      <Badge variant="default" className="text-lg py-1 px-3">
                        {user?.subscription_tier || 'Free'}
                      </Badge>
                    </div>
                  </div>
                  
                  <div className="space-y-2">
                    <Label>Status</Label>
                    <div>
                      <Badge variant={user?.subscription_status === 'active' ? 'default' : 'secondary'}>
                        {user?.subscription_status || 'Active'}
                      </Badge>
                    </div>
                  </div>
                </div>

                <div className="border-t pt-6">
                  <h3 className="font-semibold mb-4">Usage Statistics</h3>
                  <div className="space-y-4">
                    <div>
                      <div className="flex justify-between text-sm mb-2">
                        <span className="text-gray-600">AI Credits</span>
                        <span className="font-medium">
                          {user?.ai_credits_used || 0} / {user?.ai_credits_limit || 0}
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-blue-600 h-2 rounded-full"
                          style={{
                            width: `${Math.min((user?.ai_credits_used / user?.ai_credits_limit) * 100, 100)}%`
                          }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between text-sm mb-2">
                        <span className="text-gray-600">Products</span>
                        <span className="font-medium">
                          {user?.product_count || 0} / {user?.product_limit || 0}
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-green-600 h-2 rounded-full"
                          style={{
                            width: `${Math.min((user?.product_count / user?.product_limit) * 100, 100)}%`
                          }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between text-sm mb-2">
                        <span className="text-gray-600">Micro Stores</span>
                        <span className="font-medium">
                          {user?.micro_store_count || 0}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="border-t pt-6 flex gap-4">
                  <Button onClick={() => navigate('/pricing')}>
                    Upgrade Plan
                  </Button>
                  {user?.subscription_tier !== 'free' && (
                    <Button variant="outline" onClick={handleCancelSubscription}>
                      Cancel Subscription
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default Settings;