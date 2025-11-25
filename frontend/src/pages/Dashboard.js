import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import axios from 'axios';
import { Sparkles, Plus, Package, Store, TrendingUp, CreditCard, Menu, LogOut, Settings, BarChart3, ShoppingCart, Key } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const Dashboard = () => {
  const navigate = useNavigate();
  const { user, logout, isAdmin } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const response = await axios.get(`${API}/subscriptions/usage`);
      setStats(response.data);
    } catch (error) {
      console.error('Failed to load stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gray-50" data-testid="dashboard">
      {/* Sidebar */}
      <aside className="fixed top-0 left-0 h-full w-64 bg-white border-r flex flex-col">
        <div className="p-6 border-b">
          <div className="flex items-center gap-2">
            <Sparkles className="w-8 h-8 text-violet-600" />
            <h1 className="text-xl font-bold">AI Commerce</h1>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-2">
          <button
            onClick={() => navigate('/dashboard')}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-lg bg-violet-50 text-violet-600 font-medium"
            data-testid="nav-dashboard-btn"
          >
            <BarChart3 className="w-5 h-5" />
            Dashboard
          </button>
          <button
            onClick={() => navigate('/products')}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-50 transition"
            data-testid="nav-products-btn"
          >
            <Package className="w-5 h-5" />
            Products
          </button>
          <button
            onClick={() => navigate('/stores')}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-50 transition"
            data-testid="nav-stores-btn"
          >
            <Store className="w-5 h-5" />
            Micro Stores
          </button>
          <button
            onClick={() => navigate('/orders')}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-50 transition"
            data-testid="nav-orders-btn"
          >
            <ShoppingCart className="w-5 h-5" />
            Orders
          </button>
          <button
            onClick={() => navigate('/pricing')}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-50 transition"
            data-testid="nav-pricing-btn"
          >
            <CreditCard className="w-5 h-5" />
            Subscription
          </button>
          <button
            onClick={() => navigate('/settings')}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-50 transition"
            data-testid="nav-settings-btn"
          >
            <Key className="w-5 h-5" />
            Settings
          </button>
          {isAdmin && (
            <button
              onClick={() => navigate('/admin')}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-50 transition"
              data-testid="nav-admin-btn"
            >
              <Settings className="w-5 h-5" />
              Admin Panel
            </button>
          )}
        </nav>

        <div className="p-4 border-t">
          <div className="flex items-center gap-3 mb-4 px-2">
            <div className="w-10 h-10 bg-violet-100 rounded-full flex items-center justify-center">
              <span className="text-violet-600 font-semibold">{user?.email?.[0]?.toUpperCase()}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">{user?.email}</p>
              <p className="text-xs text-gray-500 capitalize">{user?.subscription_tier}</p>
            </div>
          </div>
          <Button
            variant="outline"
            className="w-full"
            onClick={handleLogout}
            data-testid="logout-btn"
          >
            <LogOut className="w-4 h-4 mr-2" />
            Logout
          </Button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="ml-64 p-8">
        <div className="max-w-7xl mx-auto">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold mb-2">Welcome back, {user?.email?.split('@')[0]}!</h1>
            <p className="text-gray-600">Here's what's happening with your store</p>
          </div>

          {/* Quick Actions */}
          <div className="grid md:grid-cols-2 gap-6 mb-8">
            <button
              onClick={() => navigate('/wizard')}
              className="p-6 bg-gradient-to-br from-violet-600 to-blue-600 text-white rounded-xl text-left hover:shadow-lg transition"
              data-testid="quick-create-product-btn"
            >
              <div className="flex items-start justify-between">
                <div>
                  <div className="w-12 h-12 bg-white/20 rounded-lg flex items-center justify-center mb-4">
                    <Plus className="w-6 h-6" />
                  </div>
                  <h3 className="text-xl font-semibold mb-2">Create Product</h3>
                  <p className="text-white/80">Use AI to generate product from images, URLs, or ideas</p>
                </div>
              </div>
            </button>

            <button
              onClick={() => navigate('/products')}
              className="p-6 bg-white border-2 border-gray-200 rounded-xl text-left hover:border-violet-300 hover:shadow-lg transition"
              data-testid="quick-view-products-btn"
            >
              <div className="flex items-start justify-between">
                <div>
                  <div className="w-12 h-12 bg-violet-100 rounded-lg flex items-center justify-center mb-4">
                    <Package className="w-6 h-6 text-violet-600" />
                  </div>
                  <h3 className="text-xl font-semibold mb-2">View Products</h3>
                  <p className="text-gray-600">Manage your product catalog</p>
                </div>
              </div>
            </button>
          </div>

          {/* Stats Grid */}
          {!loading && stats && (
            <div className="grid md:grid-cols-4 gap-6 mb-8">
              <div className="bg-white p-6 rounded-xl border" data-testid="stat-ai-credits">
                <div className="flex items-center justify-between mb-4">
                  <Sparkles className="w-8 h-8 text-violet-600" />
                </div>
                <p className="text-2xl font-bold">{stats.ai_credits_limit - stats.ai_credits_used}</p>
                <p className="text-gray-600 text-sm">AI Credits Left</p>
                <div className="mt-2 bg-gray-100 rounded-full h-2">
                  <div
                    className="bg-violet-600 h-2 rounded-full"
                    style={{ width: `${((stats.ai_credits_limit - stats.ai_credits_used) / stats.ai_credits_limit) * 100}%` }}
                  />
                </div>
              </div>

              <div className="bg-white p-6 rounded-xl border" data-testid="stat-products">
                <div className="flex items-center justify-between mb-4">
                  <Package className="w-8 h-8 text-blue-600" />
                </div>
                <p className="text-2xl font-bold">{stats.product_count}</p>
                <p className="text-gray-600 text-sm">Products Created</p>
                <p className="text-xs text-gray-500 mt-1">Limit: {stats.product_limit}</p>
              </div>

              <div className="bg-white p-6 rounded-xl border" data-testid="stat-stores">
                <div className="flex items-center justify-between mb-4">
                  <Store className="w-8 h-8 text-green-600" />
                </div>
                <p className="text-2xl font-bold">{stats.micro_store_count}</p>
                <p className="text-gray-600 text-sm">Micro Stores</p>
                <p className="text-xs text-gray-500 mt-1">Active</p>
              </div>

              <div className="bg-white p-6 rounded-xl border" data-testid="stat-api-calls">
                <div className="flex items-center justify-between mb-4">
                  <TrendingUp className="w-8 h-8 text-orange-600" />
                </div>
                <p className="text-2xl font-bold">{stats.api_calls_today}</p>
                <p className="text-gray-600 text-sm">API Calls Today</p>
                <p className="text-xs text-gray-500 mt-1">This month</p>
              </div>
            </div>
          )}

          {/* Getting Started */}
          <div className="bg-white rounded-xl border p-8">
            <h2 className="text-2xl font-bold mb-6">Get Started</h2>
            <div className="space-y-4">
              <div className="flex items-start gap-4">
                <div className="w-8 h-8 bg-violet-600 text-white rounded-full flex items-center justify-center font-semibold flex-shrink-0">
                  1
                </div>
                <div>
                  <h3 className="font-semibold mb-1">Create Your First Product</h3>
                  <p className="text-gray-600 text-sm mb-2">Upload an image, paste a URL, or describe your product idea</p>
                  <Button size="sm" onClick={() => navigate('/wizard')} data-testid="getting-started-create-btn">
                    Start Creating
                  </Button>
                </div>
              </div>

              <div className="flex items-start gap-4">
                <div className="w-8 h-8 bg-gray-200 text-gray-600 rounded-full flex items-center justify-center font-semibold flex-shrink-0">
                  2
                </div>
                <div>
                  <h3 className="font-semibold mb-1">Generate Micro Store</h3>
                  <p className="text-gray-600 text-sm">Create a beautiful product page with payment links</p>
                </div>
              </div>

              <div className="flex items-start gap-4">
                <div className="w-8 h-8 bg-gray-200 text-gray-600 rounded-full flex items-center justify-center font-semibold flex-shrink-0">
                  3
                </div>
                <div>
                  <h3 className="font-semibold mb-1">Share & Sell</h3>
                  <p className="text-gray-600 text-sm">Share your store link on social media and start selling</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
