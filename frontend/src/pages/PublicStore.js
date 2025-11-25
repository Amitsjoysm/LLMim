import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Separator } from '../components/ui/separator';
import { toast } from 'sonner';
import { ShoppingCart, Star, Share2, Eye, CheckCircle, ExternalLink } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const PublicStore = () => {
  const { slug } = useParams();
  const [loading, setLoading] = useState(true);
  const [store, setStore] = useState(null);
  const [product, setProduct] = useState(null);
  const [selectedVariant, setSelectedVariant] = useState(null);

  useEffect(() => {
    fetchStore();
  }, [slug]);

  const fetchStore = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/stores/${slug}`);
      setStore(response.data.store);
      setProduct(response.data.product);
      
      // Track view
      await axios.post(`${BACKEND_URL}/api/stores/${slug}/view`);
    } catch (error) {
      toast.error('Store not found');
      console.error('Fetch store error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleShare = async () => {
    const url = window.location.href;
    if (navigator.share) {
      try {
        await navigator.share({
          title: product?.title || 'Check out this product',
          text: product?.short_description || '',
          url: url
        });
      } catch (error) {
        console.error('Share failed:', error);
      }
    } else {
      navigator.clipboard.writeText(url);
      toast.success('Link copied to clipboard!');
    }
  };

  const handleBuyNow = (paymentProvider) => {
    const paymentLink = store?.payment_links?.[paymentProvider];
    if (paymentLink) {
      window.open(paymentLink, '_blank');
    } else {
      toast.error('Payment link not available');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading store...</p>
        </div>
      </div>
    );
  }

  if (!store || !product) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-50">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle>Store Not Found</CardTitle>
            <CardDescription>The store you're looking for doesn't exist or has been removed.</CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShoppingCart className="h-6 w-6 text-blue-600" />
              <span className="text-xl font-bold text-gray-900">AI Commerce</span>
            </div>
            <Button variant="ghost" size="sm" onClick={handleShare}>
              <Share2 className="h-4 w-4 mr-2" />
              Share
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <div className="max-w-6xl mx-auto">
          <div className="grid md:grid-cols-2 gap-8">
            {/* Product Images */}
            <div className="space-y-4">
              <div className="aspect-square rounded-lg overflow-hidden bg-white shadow-lg">
                {product.images && product.images.length > 0 ? (
                  <img
                    src={product.images[0]}
                    alt={product.title}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center bg-gray-100">
                    <ShoppingCart className="h-24 w-24 text-gray-300" />
                  </div>
                )}
              </div>
              
              {/* Thumbnail Gallery */}
              {product.images && product.images.length > 1 && (
                <div className="grid grid-cols-4 gap-2">
                  {product.images.slice(1, 5).map((img, idx) => (
                    <div key={idx} className="aspect-square rounded-md overflow-hidden bg-white shadow">
                      <img src={img} alt={`${product.title} ${idx + 2}`} className="w-full h-full object-cover" />
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Product Details */}
            <div className="space-y-6">
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <Badge variant="secondary">{product.type}</Badge>
                  {product.ai_optimized && (
                    <Badge variant="default" className="bg-green-600">
                      <CheckCircle className="h-3 w-3 mr-1" />
                      AI Optimized
                    </Badge>
                  )}
                </div>
                
                <h1 className="text-4xl font-bold text-gray-900 mb-2">
                  {product.title}
                </h1>
                
                <p className="text-xl text-gray-600 mb-4">
                  {product.short_description}
                </p>

                <div className="flex items-baseline gap-2">
                  <span className="text-4xl font-bold text-blue-600">
                    {product.currency || 'USD'} {product.price}
                  </span>
                </div>

                {product.ai_readiness_score && (
                  <div className="mt-4 flex items-center gap-2">
                    <div className="flex items-center">
                      {[...Array(5)].map((_, i) => (
                        <Star
                          key={i}
                          className={`h-5 w-5 ${
                            i < Math.round(product.ai_readiness_score / 20)
                              ? 'text-yellow-400 fill-yellow-400'
                              : 'text-gray-300'
                          }`}
                        />
                      ))}
                    </div>
                    <span className="text-sm text-gray-600">
                      AI Score: {product.ai_readiness_score}/100
                    </span>
                  </div>
                )}
              </div>

              <Separator />

              {/* Variants */}
              {product.variants && product.variants.length > 0 && (
                <div>
                  <h3 className="font-semibold text-gray-900 mb-2">Options</h3>
                  <div className="flex flex-wrap gap-2">
                    {product.variants.map((variant, idx) => (
                      <Button
                        key={idx}
                        variant={selectedVariant === variant ? 'default' : 'outline'}
                        size="sm"
                        onClick={() => setSelectedVariant(variant)}
                      >
                        {variant}
                      </Button>
                    ))}
                  </div>
                </div>
              )}

              {/* Buy Buttons */}
              <div className="space-y-3">
                {store.payment_links?.stripe && (
                  <Button
                    className="w-full h-12 text-lg bg-blue-600 hover:bg-blue-700"
                    onClick={() => handleBuyNow('stripe')}
                  >
                    <ShoppingCart className="mr-2 h-5 w-5" />
                    Buy Now with Stripe
                  </Button>
                )}
                
                {store.payment_links?.razorpay && (
                  <Button
                    className="w-full h-12 text-lg bg-purple-600 hover:bg-purple-700"
                    onClick={() => handleBuyNow('razorpay')}
                  >
                    <ShoppingCart className="mr-2 h-5 w-5" />
                    Buy Now with Razorpay
                  </Button>
                )}
              </div>

              {/* Stats */}
              <div className="flex items-center gap-6 pt-4 border-t">
                <div className="flex items-center gap-2 text-gray-600">
                  <Eye className="h-4 w-4" />
                  <span className="text-sm">{store.views || 0} views</span>
                </div>
                <div className="flex items-center gap-2 text-gray-600">
                  <ShoppingCart className="h-4 w-4" />
                  <span className="text-sm">{store.conversions || 0} sales</span>
                </div>
              </div>
            </div>
          </div>

          {/* Full Description */}
          <Card className="mt-8">
            <CardHeader>
              <CardTitle>Product Description</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="prose prose-gray max-w-none">
                <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">
                  {product.description}
                </p>
              </div>
            </CardContent>
          </Card>

          {/* SEO & Keywords */}
          {product.metadata?.keywords && product.metadata.keywords.length > 0 && (
            <Card className="mt-4">
              <CardHeader>
                <CardTitle>Features & Keywords</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {product.metadata.keywords.map((keyword, idx) => (
                    <Badge key={idx} variant="outline">
                      {keyword}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-16">
        <div className="container mx-auto px-4 py-8 text-center">
          <p className="text-gray-600">
            Powered by <span className="font-semibold text-blue-600">AI Commerce Platform</span>
          </p>
          <Button variant="link" size="sm" className="mt-2">
            <ExternalLink className="h-3 w-3 mr-1" />
            Create your own store
          </Button>
        </div>
      </footer>
    </div>
  );
};

export default PublicStore;