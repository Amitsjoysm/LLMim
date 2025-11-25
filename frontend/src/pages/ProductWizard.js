import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { toast } from 'sonner';
import { ArrowLeft, ArrowRight, Sparkles, Link as LinkIcon, Image, FileText, Lightbulb, Instagram, CheckCircle } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const INPUT_MODES = [
  { id: 'idea', name: 'Product Idea', icon: Lightbulb, description: 'Describe your product idea' },
  { id: 'url', name: 'Website URL', icon: LinkIcon, description: 'Import from existing website' },
  { id: 'image', name: 'Product Image', icon: Image, description: 'Upload product photo' },
  { id: 'pdf', name: 'PDF Catalog', icon: FileText, description: 'Upload product catalog' },
  { id: 'social', name: 'Social Media', icon: Instagram, description: 'Import from Instagram/Facebook' },
  { id: 'manual', name: 'Manual Entry', icon: CheckCircle, description: 'Enter details manually' },
];

const ProductWizard = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [mode, setMode] = useState(null);
  const [loading, setLoading] = useState(false);

  // Form data
  const [formData, setFormData] = useState({
    idea: '',
    url: '',
    imageUrl: '',
    imageDescription: '',
    pdfText: '',
    socialLink: '',
    socialDescription: '',
    title: '',
    description: '',
    price: '',
    currency: 'USD',
    type: 'physical'
  });

  const handleModeSelect = (modeId) => {
    setMode(modeId);
    setStep(2);
  };

  const handleInputChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async () => {
    setLoading(true);

    try {
      let inputData = {};

      switch (mode) {
        case 'idea':
          inputData = { idea: formData.idea };
          break;
        case 'url':
          inputData = { url: formData.url };
          break;
        case 'image':
          inputData = { image_url: formData.imageUrl, description: formData.imageDescription };
          break;
        case 'pdf':
          inputData = { text: formData.pdfText };
          break;
        case 'social':
          inputData = { link: formData.socialLink, description: formData.socialDescription };
          break;
        case 'manual':
          inputData = {
            title: formData.title,
            description: formData.description,
            price: parseFloat(formData.price),
            currency: formData.currency,
            type: formData.type
          };
          break;
      }

      const response = await axios.post(`${API}/products/create`, {
        input_mode: mode,
        data: inputData
      });

      toast.success('Product created successfully!');
      navigate('/products');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create product');
    } finally {
      setLoading(false);
    }
  };

  const renderStepContent = () => {
    if (step === 1) {
      return (
        <div>
          <h2 className="text-3xl font-bold mb-2">How do you want to create your product?</h2>
          <p className="text-gray-600 mb-8">Choose your preferred input method</p>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {INPUT_MODES.map((inputMode) => {
              const Icon = inputMode.icon;
              return (
                <button
                  key={inputMode.id}
                  onClick={() => handleModeSelect(inputMode.id)}
                  className="p-6 border-2 rounded-xl text-left hover:border-violet-600 hover:shadow-lg transition"
                  data-testid={`mode-${inputMode.id}-btn`}
                >
                  <div className="w-12 h-12 bg-violet-100 rounded-lg flex items-center justify-center mb-4">
                    <Icon className="w-6 h-6 text-violet-600" />
                  </div>
                  <h3 className="text-lg font-semibold mb-2">{inputMode.name}</h3>
                  <p className="text-gray-600 text-sm">{inputMode.description}</p>
                </button>
              );
            })}
          </div>
        </div>
      );
    }

    if (step === 2) {
      return (
        <div className="max-w-2xl mx-auto">
          <h2 className="text-3xl font-bold mb-2">Enter Product Information</h2>
          <p className="text-gray-600 mb-8">{INPUT_MODES.find(m => m.id === mode)?.description}</p>

          <div className="space-y-6">
            {mode === 'idea' && (
              <div>
                <Label htmlFor="idea">Product Idea</Label>
                <Textarea
                  id="idea"
                  value={formData.idea}
                  onChange={(e) => handleInputChange('idea', e.target.value)}
                  placeholder="Describe your product idea... e.g., 'Handmade organic candles with essential oils'"
                  rows={6}
                  className="mt-2"
                  data-testid="wizard-idea-input"
                />
                <p className="text-sm text-gray-500 mt-2">AI will generate a complete product listing from your description</p>
              </div>
            )}

            {mode === 'url' && (
              <div>
                <Label htmlFor="url">Website URL</Label>
                <Input
                  id="url"
                  type="url"
                  value={formData.url}
                  onChange={(e) => handleInputChange('url', e.target.value)}
                  placeholder="https://example.com/product"
                  className="mt-2"
                  data-testid="wizard-url-input"
                />
                <p className="text-sm text-gray-500 mt-2">We'll extract product details from the webpage</p>
              </div>
            )}

            {mode === 'image' && (
              <>
                <div>
                  <Label htmlFor="imageUrl">Image URL</Label>
                  <Input
                    id="imageUrl"
                    type="url"
                    value={formData.imageUrl}
                    onChange={(e) => handleInputChange('imageUrl', e.target.value)}
                    placeholder="https://example.com/image.jpg"
                    className="mt-2"
                    data-testid="wizard-image-url-input"
                  />
                </div>
                <div>
                  <Label htmlFor="imageDescription">What's in the image? (Optional)</Label>
                  <Textarea
                    id="imageDescription"
                    value={formData.imageDescription}
                    onChange={(e) => handleInputChange('imageDescription', e.target.value)}
                    placeholder="Describe what you see in the image..."
                    rows={3}
                    className="mt-2"
                    data-testid="wizard-image-desc-input"
                  />
                </div>
              </>
            )}

            {mode === 'pdf' && (
              <div>
                <Label htmlFor="pdfText">PDF Content</Label>
                <Textarea
                  id="pdfText"
                  value={formData.pdfText}
                  onChange={(e) => handleInputChange('pdfText', e.target.value)}
                  placeholder="Paste text content from your PDF catalog..."
                  rows={8}
                  className="mt-2"
                  data-testid="wizard-pdf-text-input"
                />
                <p className="text-sm text-gray-500 mt-2">Copy and paste product details from your PDF</p>
              </div>
            )}

            {mode === 'social' && (
              <>
                <div>
                  <Label htmlFor="socialLink">Social Media Link</Label>
                  <Input
                    id="socialLink"
                    type="url"
                    value={formData.socialLink}
                    onChange={(e) => handleInputChange('socialLink', e.target.value)}
                    placeholder="https://instagram.com/p/..."
                    className="mt-2"
                    data-testid="wizard-social-link-input"
                  />
                </div>
                <div>
                  <Label htmlFor="socialDescription">Product Description</Label>
                  <Textarea
                    id="socialDescription"
                    value={formData.socialDescription}
                    onChange={(e) => handleInputChange('socialDescription', e.target.value)}
                    placeholder="Describe the product from your social post..."
                    rows={4}
                    className="mt-2"
                    data-testid="wizard-social-desc-input"
                  />
                </div>
              </>
            )}

            {mode === 'manual' && (
              <>
                <div>
                  <Label htmlFor="title">Product Title</Label>
                  <Input
                    id="title"
                    value={formData.title}
                    onChange={(e) => handleInputChange('title', e.target.value)}
                    placeholder="e.g., Organic Lavender Candle"
                    className="mt-2"
                    data-testid="wizard-manual-title-input"
                  />
                </div>
                <div>
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    value={formData.description}
                    onChange={(e) => handleInputChange('description', e.target.value)}
                    placeholder="Detailed product description..."
                    rows={6}
                    className="mt-2"
                    data-testid="wizard-manual-desc-input"
                  />
                </div>
                <div className="grid md:grid-cols-2 gap-6">
                  <div>
                    <Label htmlFor="price">Price</Label>
                    <Input
                      id="price"
                      type="number"
                      step="0.01"
                      value={formData.price}
                      onChange={(e) => handleInputChange('price', e.target.value)}
                      placeholder="29.99"
                      className="mt-2"
                      data-testid="wizard-manual-price-input"
                    />
                  </div>
                  <div>
                    <Label htmlFor="type">Product Type</Label>
                    <select
                      id="type"
                      value={formData.type}
                      onChange={(e) => handleInputChange('type', e.target.value)}
                      className="mt-2 w-full p-2 border-2 border-gray-200 rounded-lg"
                      data-testid="wizard-manual-type-select"
                    >
                      <option value="physical">Physical Product</option>
                      <option value="digital">Digital Product</option>
                      <option value="service">Service</option>
                    </select>
                  </div>
                </div>
              </>
            )}
          </div>

          <div className="flex gap-4 mt-8">
            <Button
              variant="outline"
              onClick={() => setStep(1)}
              data-testid="wizard-back-btn"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <Button
              className="flex-1 bg-violet-600 hover:bg-violet-700"
              onClick={handleSubmit}
              disabled={loading}
              data-testid="wizard-create-btn"
            >
              {loading ? (
                <>
                  <Sparkles className="w-4 h-4 mr-2 animate-spin" />
                  Creating with AI...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4 mr-2" />
                  Create Product
                </>
              )}
            </Button>
          </div>
        </div>
      );
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              onClick={() => navigate('/dashboard')}
              data-testid="wizard-exit-btn"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Exit
            </Button>
            <div className="flex items-center gap-2">
              <Sparkles className="w-6 h-6 text-violet-600" />
              <h1 className="text-xl font-bold">Product Wizard</h1>
            </div>
          </div>
          <div className="text-sm text-gray-600">
            Step {step} of 2
          </div>
        </div>
      </header>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {renderStepContent()}
      </main>
    </div>
  );
};

export default ProductWizard;
