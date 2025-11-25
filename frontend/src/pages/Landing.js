import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { ArrowRight, Sparkles, Zap, Globe, ShoppingBag } from 'lucide-react';

const Landing = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <Sparkles className="w-8 h-8 text-violet-600" />
            <h1 className="text-2xl font-bold">AI Commerce</h1>
          </div>
          <div className="flex gap-4">
            <Button
              variant="ghost"
              onClick={() => navigate('/login')}
              data-testid="header-login-btn"
            >
              Login
            </Button>
            <Button
              onClick={() => navigate('/register')}
              data-testid="header-register-btn"
            >
              Get Started
            </Button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-violet-50 to-blue-50 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-4xl mx-auto">
            <div className="inline-flex items-center gap-2 bg-violet-100 text-violet-700 px-4 py-2 rounded-full text-sm font-medium mb-6">
              <Sparkles className="w-4 h-4" />
              AI-Powered Commerce Platform
            </div>
            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold mb-6 leading-tight">
              Build Your Online Store
              <span className="block text-violet-600">in Minutes</span>
            </h1>
            <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
              Transform products into AI-optimized stores with ChatGPT integration, 
              SEO magic, and instant payment links. No coding required.
            </p>
            <div className="flex gap-4 justify-center">
              <Button
                size="lg"
                onClick={() => navigate('/register')}
                className="bg-violet-600 hover:bg-violet-700 text-lg px-8"
                data-testid="hero-get-started-btn"
              >
                Start Free Trial
                <ArrowRight className="ml-2 w-5 h-5" />
              </Button>
              <Button
                size="lg"
                variant="outline"
                onClick={() => navigate('/login')}
                className="text-lg px-8"
                data-testid="hero-login-btn"
              >
                Sign In
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Everything You Need to Sell Online</h2>
            <p className="text-xl text-gray-600">Powerful features for modern commerce</p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8">
            <div className="p-6 border rounded-xl hover:shadow-lg transition" data-testid="feature-ai-card">
              <div className="w-12 h-12 bg-violet-100 rounded-lg flex items-center justify-center mb-4">
                <Sparkles className="w-6 h-6 text-violet-600" />
              </div>
              <h3 className="text-xl font-semibold mb-2">AI Product Generator</h3>
              <p className="text-gray-600">
                Upload images, URLs, or ideas. AI creates complete product listings instantly.
              </p>
            </div>

            <div className="p-6 border rounded-xl hover:shadow-lg transition" data-testid="feature-chatgpt-card">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4">
                <Globe className="w-6 h-6 text-blue-600" />
              </div>
              <h3 className="text-xl font-semibold mb-2">ChatGPT Commerce</h3>
              <p className="text-gray-600">
                Generate ChatGPT-ready product feeds for in-chat purchases.
              </p>
            </div>

            <div className="p-6 border rounded-xl hover:shadow-lg transition" data-testid="feature-stores-card">
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mb-4">
                <ShoppingBag className="w-6 h-6 text-green-600" />
              </div>
              <h3 className="text-xl font-semibold mb-2">Micro Stores</h3>
              <p className="text-gray-600">
                Instant product pages with payment links. Perfect for social selling.
              </p>
            </div>

            <div className="p-6 border rounded-xl hover:shadow-lg transition" data-testid="feature-payments-card">
              <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center mb-4">
                <Zap className="w-6 h-6 text-orange-600" />
              </div>
              <h3 className="text-xl font-semibold mb-2">Instant Payments</h3>
              <p className="text-gray-600">
                Stripe & Razorpay integration. Accept payments globally in minutes.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 bg-violet-600 text-white">
        <div className="max-w-4xl mx-auto text-center px-4">
          <h2 className="text-4xl sm:text-5xl font-bold mb-6">
            Ready to Launch Your Store?
          </h2>
          <p className="text-xl mb-8 opacity-90">
            Join thousands of sellers using AI to grow their business
          </p>
          <Button
            size="lg"
            onClick={() => navigate('/register')}
            className="bg-white text-violet-600 hover:bg-gray-100 text-lg px-8"
            data-testid="cta-get-started-btn"
          >
            Get Started Free
            <ArrowRight className="ml-2 w-5 h-5" />
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-50 py-12 border-t">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center text-gray-600">
          <p>&copy; 2025 AI Commerce Platform. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
};

export default Landing;
