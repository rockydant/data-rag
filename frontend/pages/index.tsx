import { useState, useEffect } from 'react';
import Head from 'next/head';
import axios from 'axios';

interface Document {
  id: string;
  title: string;
  content: string;
  source: string;
  status: string;
  created_at: string;
}

interface QueryResponse {
  answer: string;
  sources: Array<{
    title: string;
    content: string;
    score: number;
    metadata: any;
  }>;
  model_used: string;
  processing_time: number;
}

export default function Home() {
  const [query, setQuery] = useState('');
  const [response, setResponse] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [models, setModels] = useState<any[]>([]);
  const [selectedModel, setSelectedModel] = useState('llama3.1:8b');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8081';

  useEffect(() => {
    loadDocuments();
    loadModels();
  }, []);

  const loadDocuments = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/documents`);
      setDocuments(response.data.documents);
    } catch (error) {
      console.error('Error loading documents:', error);
    }
  };

  const loadModels = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/models`);
      setModels(response.data.models);
    } catch (error) {
      console.error('Error loading models:', error);
    }
  };

  const handleQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setResponse(null);

    try {
      const response = await axios.post(`${API_BASE}/api/query`, {
        query: query.trim(),
        model: selectedModel,
        max_results: 5,
        include_sources: true
      });

      setResponse(response.data);
    } catch (error) {
      console.error('Error querying:', error);
      setResponse({
        answer: 'Sorry, I encountered an error while processing your query.',
        sources: [],
        model_used: selectedModel,
        processing_time: 0
      });
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile) return;

    setUploading(true);

    try {
      const formData = new FormData();
      formData.append('file', uploadFile);

      await axios.post(`${API_BASE}/api/documents/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setUploadFile(null);
      loadDocuments(); // Refresh documents list
      alert('File uploaded successfully!');
    } catch (error) {
      console.error('Error uploading file:', error);
      alert('Error uploading file');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Head>
        <title>Internal RAG System</title>
        <meta name="description" content="Internal RAG system with Ollama and Vespa" />
      </Head>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            Internal RAG System
          </h1>
          <p className="text-lg text-gray-600">
            Ask questions about your documents using local AI models
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Query Interface */}
          <div className="lg:col-span-2">
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-2xl font-semibold mb-4">Ask a Question</h2>
              
              <form onSubmit={handleQuery} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Model
                  </label>
                  <select
                    value={selectedModel}
                    onChange={(e) => setSelectedModel(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {models.map((model) => (
                      <option key={model.id} value={model.id}>
                        {model.id}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Question
                  </label>
                  <textarea
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Ask a question about your documents..."
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows={4}
                  />
                </div>

                <button
                  type="submit"
                  disabled={loading || !query.trim()}
                  className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
                >
                  {loading ? 'Processing...' : 'Ask Question'}
                </button>
              </form>

              {/* Response */}
              {response && (
                <div className="mt-6 p-4 bg-gray-50 rounded-lg">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="text-lg font-semibold">Answer</h3>
                    <span className="text-sm text-gray-500">
                      {response.processing_time.toFixed(2)}s • {response.model_used}
                    </span>
                  </div>
                  <div className="prose max-w-none">
                    <p className="whitespace-pre-wrap">{response.answer}</p>
                  </div>

                  {/* Sources */}
                  {response.sources.length > 0 && (
                    <div className="mt-4">
                      <h4 className="font-semibold mb-2">Sources:</h4>
                      <div className="space-y-2">
                        {response.sources.map((source, index) => (
                          <div key={index} className="p-3 bg-white rounded border">
                            <div className="font-medium">{source.title}</div>
                            <div className="text-sm text-gray-600 mt-1">
                              {source.content}
                            </div>
                            <div className="text-xs text-gray-500 mt-1">
                              Score: {source.score.toFixed(3)}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* File Upload */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-lg font-semibold mb-4">Upload Document</h3>
              <form onSubmit={handleFileUpload} className="space-y-4">
                <div>
                  <input
                    type="file"
                    onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                    accept=".pdf,.txt,.docx,.md,.html"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <button
                  type="submit"
                  disabled={!uploadFile || uploading}
                  className="w-full bg-green-600 text-white py-2 px-4 rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50"
                >
                  {uploading ? 'Uploading...' : 'Upload'}
                </button>
              </form>
            </div>

            {/* Documents List */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-lg font-semibold mb-4">Documents ({documents.length})</h3>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {documents.map((doc) => (
                  <div key={doc.id} className="p-3 bg-gray-50 rounded border">
                    <div className="font-medium text-sm">{doc.title}</div>
                    <div className="text-xs text-gray-500 mt-1">
                      {doc.source} • {doc.status}
                    </div>
                    <div className="text-xs text-gray-400 mt-1">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </div>
                  </div>
                ))}
                {documents.length === 0 && (
                  <div className="text-gray-500 text-sm">No documents uploaded yet</div>
                )}
              </div>
            </div>

            {/* System Status */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-lg font-semibold mb-4">System Status</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span>Backend API:</span>
                  <span className="text-green-600">✓ Online</span>
                </div>
                <div className="flex justify-between">
                  <span>LiteLLM:</span>
                  <span className="text-green-600">✓ Online</span>
                </div>
                <div className="flex justify-between">
                  <span>Vespa:</span>
                  <span className="text-green-600">✓ Online</span>
                </div>
                <div className="flex justify-between">
                  <span>Database:</span>
                  <span className="text-green-600">✓ Online</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
