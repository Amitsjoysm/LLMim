import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import { Store, ExternalLink, Trash2, Eye, TrendingUp, Plus } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const Stores = () => {
  const navigate = useNavigate();
  const [stores, setStores] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState('');

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [storesRes, productsRes] = await Promise.all([
        axios.get(`${API}/stores/list`),
        axios.get(`${API}/products/list`)
      ]);
      setStores(storesRes.data);
      setProducts(productsRes.data);
    } catch (error) {
      toast.error('Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const createStore = async () => {
    if (!selectedProduct) {
      toast.error('Please select a product');
      return;
    }

    try {
      await axios.post(`${API}/stores/create`, { product_id: selectedProduct });
      toast.success('Micro store created successfully!');
      setShowCreateDialog(false);
      setSelectedProduct('');
      loadData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create store');
    }
  };

  const deleteStore = async (storeId) => {
    if (!window.confirm('Are you sure you want to delete this store?')) return;

    try {
      await axios.delete(`${API}/stores/${storeId}`);
      toast.success('Store deleted');
      loadData();
    } catch (error) {
      toast.error('Failed to delete store');
    }
  };

  const copyStoreLink = (slug) => {
    const link = `${window.location.origin}/p/${slug}`;
    navigator.clipboard.writeText(link);
    toast.success('Store link copied to clipboard!');
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-violet-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold flex items-center gap-2">
              <Store className="w-8 h-8 text-violet-600" />
              Micro Stores
            </h1>
            <p className="text-gray-600 mt-2">Manage your product landing pages</p>
          </div>
          <Button onClick={() => setShowCreateDialog(true)}>
            <Plus className="w-4 h-4 mr-2" />
            Create Store
          </Button>
        </div>

        {stores.length === 0 ? (
          <Card>
            <CardContent className="text-center py-12">
              <Store className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-xl font-semibold mb-2">No stores yet</h3>
              <p className="text-gray-600 mb-4">Create your first micro store to start selling</p>
              <Button onClick={() => setShowCreateDialog(true)}>
                Create Your First Store
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {stores.map((store) => (
              <Card key={store.id} className="hover:shadow-lg transition-shadow">
                <CardHeader>
                  <div className="flex justify-between items-start">
                    <div>
                      <CardTitle className="text-lg">{store.slug}</CardTitle>
                      <CardDescription>Product Store</CardDescription>
                    </div>
                    <Badge variant={store.enabled ? "default" : "secondary"}>
                      {store.enabled ? 'Active' : 'Disabled'}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2 text-gray-600">
                        <Eye className="w-4 h-4" />
                        <span>{store.views} views</span>
                      </div>
                      <div className="flex items-center gap-2 text-gray-600">
                        <TrendingUp className="w-4 h-4" />
                        <span>{store.conversions} sales</span>
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        className="flex-1"
                        size="sm"
                        onClick={() => copyStoreLink(store.slug)}
                      >
                        <ExternalLink className="w-4 h-4 mr-1" />
                        Copy Link
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => deleteStore(store.id)}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Create Store Dialog */}
        {showCreateDialog && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <Card className="w-full max-w-md">
              <CardHeader>
                <CardTitle>Create Micro Store</CardTitle>
                <CardDescription>Select a product for your new store</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <select
                    className="w-full border rounded-md px-3 py-2"
                    value={selectedProduct}
                    onChange={(e) => setSelectedProduct(e.target.value)}
                  >
                    <option value="">Select a product...</option>
                    {products.map((product) => (
                      <option key={product.id} value={product.id}>
                        {product.title} - ${product.price}
                      </option>
                    ))}
                  </select>

                  <div className="flex gap-2">
                    <Button onClick={createStore} className="flex-1">Create Store</Button>
                    <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
                      Cancel
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
};

export default Stores;
