import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { Plus, Package, Sparkles, Trash2, Edit, TrendingUp, ExternalLink, ArrowLeft } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const Products = () => {
  const navigate = useNavigate();
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadProducts();
  }, []);

  const loadProducts = async () => {
    try {
      const response = await axios.get(`${API}/products/list`);
      setProducts(response.data);
    } catch (error) {
      toast.error('Failed to load products');
    } finally {
      setLoading(false);
    }
  };

  const handleOptimize = async (productId) => {
    try {
      toast.loading('Optimizing product with AI...');
      await axios.post(`${API}/products/${productId}/optimize`);
      toast.success('Product optimized!');
      loadProducts();
    } catch (error) {
      toast.error('Optimization failed');
    }
  };

  const handleDelete = async (productId) => {
    if (!window.confirm('Are you sure you want to delete this product?')) return;

    try {
      await axios.delete(`${API}/products/${productId}`);
      toast.success('Product deleted');
      loadProducts();
    } catch (error) {
      toast.error('Failed to delete product');
    }
  };

  const handlePublish = async (productId, currentStatus) => {
    try {
      const newStatus = currentStatus === 'published' ? 'draft' : 'published';
      await axios.put(`${API}/products/${productId}`, { status: newStatus });
      toast.success(`Product ${newStatus === 'published' ? 'published' : 'unpublished'}`);
      loadProducts();
    } catch (error) {
      toast.error('Failed to update product');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-4">
              <Button
                variant="ghost"
                onClick={() => navigate('/dashboard')}
                data-testid="products-back-btn"
              >
                <ArrowLeft className="w-4 h-4 mr-2" />
                Dashboard
              </Button>
              <h1 className="text-2xl font-bold">Products</h1>
            </div>
            <Button
              onClick={() => navigate('/wizard')}
              className="bg-violet-600 hover:bg-violet-700"
              data-testid="products-create-btn"
            >
              <Plus className="w-4 h-4 mr-2" />
              Create Product
            </Button>
          </div>
        </div>
      </header>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-violet-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading products...</p>
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-12" data-testid="products-empty-state">
            <Package className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h2 className="text-2xl font-semibold mb-2">No products yet</h2>
            <p className="text-gray-600 mb-6">Create your first product to get started</p>
            <Button
              onClick={() => navigate('/wizard')}
              className="bg-violet-600 hover:bg-violet-700"
              data-testid="empty-create-btn"
            >
              <Plus className="w-4 h-4 mr-2" />
              Create Product
            </Button>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="products-grid">
            {products.map((product) => (
              <div
                key={product.id}
                className="bg-white border rounded-xl overflow-hidden hover:shadow-lg transition"
                data-testid={`product-card-${product.id}`}
              >
                {product.images && product.images.length > 0 ? (
                  <div className="h-48 bg-gray-100 flex items-center justify-center">
                    <img
                      src={product.images[0]}
                      alt={product.title}
                      className="h-full w-full object-cover"
                    />
                  </div>
                ) : (
                  <div className="h-48 bg-gradient-to-br from-violet-100 to-blue-100 flex items-center justify-center">
                    <Package className="w-16 h-16 text-violet-600" />
                  </div>
                )}

                <div className="p-6">
                  <div className="flex items-start justify-between mb-2">
                    <h3 className="text-lg font-semibold line-clamp-2">{product.title}</h3>
                    {product.ai_optimized && (
                      <div className="flex-shrink-0 ml-2">
                        <Sparkles className="w-5 h-5 text-violet-600" />
                      </div>
                    )}
                  </div>

                  <p className="text-gray-600 text-sm line-clamp-2 mb-4">
                    {product.description}
                  </p>

                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <p className="text-2xl font-bold">
                        {product.currency} {product.price.toFixed(2)}
                      </p>
                      <p className="text-xs text-gray-500 capitalize">{product.type}</p>
                    </div>
                    {product.ai_readiness_score > 0 && (
                      <div className="text-right">
                        <p className="text-sm font-semibold text-violet-600">
                          {product.ai_readiness_score}%
                        </p>
                        <p className="text-xs text-gray-500">AI Ready</p>
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-2 mb-4">
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-medium ${
                        product.status === 'published'
                          ? 'bg-green-100 text-green-700'
                          : 'bg-gray-100 text-gray-700'
                      }`}
                    >
                      {product.status}
                    </span>
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-700 capitalize">
                      {product.input_mode}
                    </span>
                  </div>

                  <div className="flex gap-2">
                    {!product.ai_optimized && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleOptimize(product.id)}
                        className="flex-1"
                        data-testid={`optimize-btn-${product.id}`}
                      >
                        <TrendingUp className="w-4 h-4 mr-1" />
                        Optimize
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant={product.status === 'published' ? 'outline' : 'default'}
                      onClick={() => handlePublish(product.id, product.status)}
                      className="flex-1"
                      data-testid={`publish-btn-${product.id}`}
                    >
                      {product.status === 'published' ? 'Unpublish' : 'Publish'}
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleDelete(product.id)}
                      data-testid={`delete-btn-${product.id}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

export default Products;
