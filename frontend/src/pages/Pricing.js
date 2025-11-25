import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import { Check, Zap, TrendingUp, Crown, ArrowRight } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const Pricing = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [plans, setPlans] = useState([]);
  const [currentUser, setCurrentUser] = useState(null);
  const [subscribing, setSubscribing] = useState(null);

  useEffect(() => {
    fetchPlans();
    fetchCurrentUser();
  }, []);

  const fetchPlans = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/subscriptions/plans`);
      setPlans(response.data.plans || []);
    } catch (error) {
      toast.error('Failed to load pricing plans');
      console.error('Fetch plans error:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchCurrentUser = async () => {
    const token = localStorage.getItem('token');
    if (token) {
      try {
        const response = await axios.get(`${BACKEND_URL}/api/auth/me`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setCurrentUser(response.data);
      } catch (error) {
        console.error('Fetch user error:', error);
      }
    }
  };

  const handleSubscribe = async (planId, planName) => {
    const token = localStorage.getItem('token');
    
    if (!token) {
      toast.error('Please log in to subscribe');
      navigate('/login');
      return;
    }

    setSubscribing(planId);
    try {
      const response = await axios.post(
        `${BACKEND_URL}/api/subscriptions/subscribe`,
        { plan_id: planId },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.data.checkout_url) {
        window.location.href = response.data.checkout_url;
      } else {
        toast.success(`Subscribed to ${planName} plan!`);
        fetchCurrentUser();
      }
    } catch (error) {
      toast.error('Subscription failed. Please try again.');
      console.error('Subscribe error:', error);
    } finally {
      setSubscribing(null);
    }
  };

  const getPlanIcon = (planName) => {
    const name = planName?.toLowerCase();
    if (name?.includes('free')) return <Zap className="h-8 w-8 text-gray-400" />;
    if (name?.includes('starter')) return <TrendingUp className="h-8 w-8 text-blue-500" />;
    if (name?.includes('pro') || name?.includes('growth')) return <Crown className="h-8 w-8 text-purple-500" />;
    if (name?.includes('enterprise')) return <Crown className="h-8 w-8 text-yellow-500" />;
    return <Zap className="h-8 w-8 text-gray-400" />;
  };

  const isCurrentPlan = (planName) => {
    return currentUser?.subscription_tier?.toLowerCase() === planName?.toLowerCase();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading pricing plans...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 py-12">
      <div className="container mx-auto px-4">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            Choose Your Plan
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Start with our free plan and upgrade as you grow. All plans include AI-powered features.
          </p>
        </div>

        {/* Pricing Cards */}
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8 max-w-7xl mx-auto">
          {plans.map((plan) => {
            const isCurrent = isCurrentPlan(plan.name);
            const isPopular = plan.name?.toLowerCase().includes('growth') || plan.name?.toLowerCase().includes('pro');
            
            return (
              <Card
                key={plan.id}
                className={`relative flex flex-col ${
                  isPopular ? 'border-blue-500 border-2 shadow-xl scale-105' : 'border-gray-200'
                } ${isCurrent ? 'bg-blue-50' : 'bg-white'}`}
              >
                {isPopular && (
                  <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
                    <Badge className="bg-blue-600 text-white px-4 py-1">
                      Most Popular
                    </Badge>
                  </div>
                )}
                
                {isCurrent && (
                  <div className="absolute -top-4 right-4">
                    <Badge variant="default" className="bg-green-600">
                      Current Plan
                    </Badge>
                  </div>
                )}

                <CardHeader className="text-center pb-8">
                  <div className="flex justify-center mb-4">
                    {getPlanIcon(plan.name)}
                  </div>
                  <CardTitle className="text-2xl mb-2">{plan.name}</CardTitle>
                  <div className="mt-4">
                    <span className="text-4xl font-bold text-gray-900">
                      ${plan.price}
                    </span>
                    <span className="text-gray-600">/{plan.interval}</span>
                  </div>
                </CardHeader>

                <CardContent className="flex-grow">
                  <ul className="space-y-3">
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">
                        <strong>{plan.features?.ai_credits?.toLocaleString() || 0}</strong> AI credits/month
                      </span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">
                        <strong>{plan.features?.products || 0}</strong> products
                      </span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">
                        <strong>{plan.features?.micro_stores || 0}</strong> micro stores
                      </span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">
                        <strong>{plan.features?.api_calls?.toLocaleString() || 0}</strong> API calls/month
                      </span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">
                        <strong>{plan.features?.team_members || 1}</strong> team member{plan.features?.team_members > 1 ? 's' : ''}
                      </span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">ChatGPT feed generation</span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">Google AI optimization</span>
                    </li>
                    <li className="flex items-start">
                      <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">Schema.org markup</span>
                    </li>
                    {plan.price > 0 && (
                      <li className="flex items-start">
                        <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                        <span className="text-gray-700">Priority support</span>
                      </li>
                    )}
                  </ul>
                </CardContent>

                <CardFooter>
                  <Button
                    className="w-full"
                    variant={isPopular ? 'default' : 'outline'}
                    disabled={isCurrent || subscribing === plan.id}
                    onClick={() => handleSubscribe(plan.id, plan.name)}
                  >
                    {isCurrent ? (
                      'Current Plan'
                    ) : subscribing === plan.id ? (
                      'Processing...'
                    ) : (
                      <>
                        {plan.price === 0 ? 'Get Started' : 'Subscribe'}
                        <ArrowRight className="ml-2 h-4 w-4" />
                      </>
                    )}
                  </Button>
                </CardFooter>
              </Card>
            );
          })}
        </div>

        {/* Features Comparison */}
        <div className="mt-16 max-w-4xl mx-auto">
          <Card>
            <CardHeader className="text-center">
              <CardTitle>All Plans Include</CardTitle>
              <CardDescription>
                Every plan comes with these powerful features
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid md:grid-cols-2 gap-4">
                <div className="flex items-start">
                  <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">6 Product Input Modes</p>
                    <p className="text-sm text-gray-600">URL, Image, PDF, Manual, Idea, Social</p>
                  </div>
                </div>
                <div className="flex items-start">
                  <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">AI-Powered Optimization</p>
                    <p className="text-sm text-gray-600">Automatic SEO and content generation</p>
                  </div>
                </div>
                <div className="flex items-start">
                  <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">Multi-Currency Support</p>
                    <p className="text-sm text-gray-600">Accept payments in multiple currencies</p>
                  </div>
                </div>
                <div className="flex items-start">
                  <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">Multi-Language Translation</p>
                    <p className="text-sm text-gray-600">Reach global customers</p>
                  </div>
                </div>
                <div className="flex items-start">
                  <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">Payment Integration</p>
                    <p className="text-sm text-gray-600">Stripe & Razorpay support</p>
                  </div>
                </div>
                <div className="flex items-start">
                  <Check className="h-5 w-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">Public API Access</p>
                    <p className="text-sm text-gray-600">Programmatic product management</p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* CTA */}
        {!currentUser && (
          <div className="text-center mt-12">
            <p className="text-gray-600 mb-4">Ready to get started?</p>
            <Button size="lg" onClick={() => navigate('/register')}>
              Create Free Account
            </Button>
          </div>
        )}
      </div>
    </div>
  );
};

export default Pricing;