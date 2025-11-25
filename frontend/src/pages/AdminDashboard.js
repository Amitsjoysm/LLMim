import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import { Users, ShoppingBag, DollarSign, TrendingUp, Settings as SettingsIcon } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const AdminDashboard = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [users, setUsers] = useState([]);
  const [plans, setPlans] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [selectedUser, setSelectedUser] = useState(null);
  const [creditAmount, setCreditAmount] = useState('');
  const [newPlan, setNewPlan] = useState({
    name: '',
    price: '',
    currency: 'USD',
    interval: 'month',
    ai_credits: '',
    products: '',
    micro_stores: '',
    api_calls: '',
    team_members: '1'
  });

  useEffect(() => {
    const token = localStorage.getItem('token');
    const user = JSON.parse(localStorage.getItem('user') || '{}');
    
    if (!token || (user.role !== 'admin' && user.role !== 'superadmin')) {
      toast.error('Access denied. Admin privileges required.');
      navigate('/dashboard');
      return;
    }

    fetchData();
  }, [navigate]);

  const fetchData = async () => {
    try {
      const token = localStorage.getItem('token');
      const config = { headers: { Authorization: `Bearer ${token}` } };

      const [usersRes, plansRes, analyticsRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/admin/users`, config),
        axios.get(`${BACKEND_URL}/api/admin/plans`, config),
        axios.get(`${BACKEND_URL}/api/admin/analytics`, config)
      ]);

      setUsers(usersRes.data.users || []);
      setPlans(plansRes.data.plans || []);
      setAnalytics(analyticsRes.data || {});
    } catch (error) {
      toast.error('Failed to load admin data');
      console.error('Admin data fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleGrantCredits = async (userId) => {
    if (!creditAmount || isNaN(creditAmount)) {
      toast.error('Please enter a valid credit amount');
      return;
    }

    try {
      const token = localStorage.getItem('token');
      await axios.post(
        `${BACKEND_URL}/api/admin/users/${userId}/credits`,
        { credits: parseInt(creditAmount) },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      toast.success('Credits granted successfully');
      setCreditAmount('');
      setSelectedUser(null);
      fetchData();
    } catch (error) {
      toast.error('Failed to grant credits');
      console.error('Grant credits error:', error);
    }
  };

  const handleCreatePlan = async (e) => {
    e.preventDefault();
    
    try {
      const token = localStorage.getItem('token');
      await axios.post(
        `${BACKEND_URL}/api/admin/plans`,
        {
          ...newPlan,
          price: parseFloat(newPlan.price),
          features: {
            ai_credits: parseInt(newPlan.ai_credits),
            products: parseInt(newPlan.products),
            micro_stores: parseInt(newPlan.micro_stores),
            api_calls: parseInt(newPlan.api_calls),
            team_members: parseInt(newPlan.team_members)
          }
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      toast.success('Plan created successfully');
      setNewPlan({
        name: '', price: '', currency: 'USD', interval: 'month',
        ai_credits: '', products: '', micro_stores: '', api_calls: '', team_members: '1'
      });
      fetchData();
    } catch (error) {
      toast.error('Failed to create plan');
      console.error('Create plan error:', error);
    }
  };

  const handleTogglePlan = async (planId, currentStatus) => {
    try {
      const token = localStorage.getItem('token');
      await axios.put(
        `${BACKEND_URL}/api/admin/plans/${planId}`,
        { active: !currentStatus },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      toast.success('Plan updated successfully');
      fetchData();
    } catch (error) {
      toast.error('Failed to update plan');
      console.error('Update plan error:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading admin dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Admin Dashboard</h1>
        <p className="text-gray-600 mt-2">Manage users, plans, and monitor platform analytics</p>
      </div>

      {/* Analytics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Users</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{analytics?.total_users || 0}</div>
            <p className="text-xs text-muted-foreground">+{analytics?.new_users_today || 0} today</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Products</CardTitle>
            <ShoppingBag className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{analytics?.total_products || 0}</div>
            <p className="text-xs text-muted-foreground">+{analytics?.products_today || 0} today</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Revenue</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${analytics?.total_revenue || 0}</div>
            <p className="text-xs text-muted-foreground">+${analytics?.revenue_today || 0} today</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">AI Credits Used</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{analytics?.total_ai_credits_used || 0}</div>
            <p className="text-xs text-muted-foreground">+{analytics?.ai_credits_today || 0} today</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="users" className="space-y-4">
        <TabsList>
          <TabsTrigger value="users">Users</TabsTrigger>
          <TabsTrigger value="plans">Subscription Plans</TabsTrigger>
          <TabsTrigger value="settings">Payment Settings</TabsTrigger>
        </TabsList>

        {/* Users Tab */}
        <TabsContent value="users" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>User Management</CardTitle>
              <CardDescription>View and manage all platform users</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Email</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead>Subscription</TableHead>
                    <TableHead>AI Credits</TableHead>
                    <TableHead>Products</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {users.map((user) => (
                    <TableRow key={user.id}>
                      <TableCell className="font-medium">{user.email}</TableCell>
                      <TableCell>
                        <Badge variant={user.role === 'superadmin' ? 'destructive' : user.role === 'admin' ? 'default' : 'secondary'}>
                          {user.role}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline">{user.subscription_tier}</Badge>
                      </TableCell>
                      <TableCell>{user.ai_credits_used} / {user.ai_credits_limit}</TableCell>
                      <TableCell>{user.product_count} / {user.product_limit}</TableCell>
                      <TableCell>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => setSelectedUser(user)}
                        >
                          Grant Credits
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          {/* Grant Credits Modal */}
          {selectedUser && (
            <Card className="border-blue-200 bg-blue-50">
              <CardHeader>
                <CardTitle>Grant Credits to {selectedUser.email}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex gap-4">
                  <Input
                    type="number"
                    placeholder="Credit amount"
                    value={creditAmount}
                    onChange={(e) => setCreditAmount(e.target.value)}
                  />
                  <Button onClick={() => handleGrantCredits(selectedUser.id)}>
                    Grant
                  </Button>
                  <Button variant="outline" onClick={() => setSelectedUser(null)}>
                    Cancel
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Plans Tab */}
        <TabsContent value="plans" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Create New Plan</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreatePlan} className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <Input
                    placeholder="Plan Name"
                    value={newPlan.name}
                    onChange={(e) => setNewPlan({ ...newPlan, name: e.target.value })}
                    required
                  />
                  <Input
                    type="number"
                    placeholder="Price"
                    value={newPlan.price}
                    onChange={(e) => setNewPlan({ ...newPlan, price: e.target.value })}
                    required
                  />
                  <Input
                    placeholder="AI Credits"
                    type="number"
                    value={newPlan.ai_credits}
                    onChange={(e) => setNewPlan({ ...newPlan, ai_credits: e.target.value })}
                    required
                  />
                  <Input
                    placeholder="Product Limit"
                    type="number"
                    value={newPlan.products}
                    onChange={(e) => setNewPlan({ ...newPlan, products: e.target.value })}
                    required
                  />
                  <Input
                    placeholder="Micro Stores"
                    type="number"
                    value={newPlan.micro_stores}
                    onChange={(e) => setNewPlan({ ...newPlan, micro_stores: e.target.value })}
                    required
                  />
                  <Input
                    placeholder="API Calls"
                    type="number"
                    value={newPlan.api_calls}
                    onChange={(e) => setNewPlan({ ...newPlan, api_calls: e.target.value })}
                    required
                  />
                </div>
                <Button type="submit">Create Plan</Button>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Existing Plans</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Price</TableHead>
                    <TableHead>AI Credits</TableHead>
                    <TableHead>Products</TableHead>
                    <TableHead>Stores</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {plans.map((plan) => (
                    <TableRow key={plan.id}>
                      <TableCell className="font-medium">{plan.name}</TableCell>
                      <TableCell>${plan.price}/{plan.interval}</TableCell>
                      <TableCell>{plan.features?.ai_credits || 0}</TableCell>
                      <TableCell>{plan.features?.products || 0}</TableCell>
                      <TableCell>{plan.features?.micro_stores || 0}</TableCell>
                      <TableCell>
                        <Badge variant={plan.active ? 'default' : 'secondary'}>
                          {plan.active ? 'Active' : 'Inactive'}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleTogglePlan(plan.id, plan.active)}
                        >
                          {plan.active ? 'Deactivate' : 'Activate'}
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Settings Tab */}
        <TabsContent value="settings">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <SettingsIcon className="h-5 w-5" />
                Payment Provider Settings
              </CardTitle>
              <CardDescription>
                Configure Stripe and Razorpay API keys for payment processing
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Button onClick={() => navigate('/admin/payment-settings')}>
                Manage Payment Settings
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default AdminDashboard;