# Ethika RAG System - Angular Frontend

A professional, modern Angular frontend for the Ethika RAG (Retrieval Augmented Generation) system with Tailwind CSS styling.

## 🚀 Features

- **Modern Angular 18** with standalone components
- **Professional UI/UX** with Tailwind CSS
- **Responsive Design** that works on all devices
- **Real-time System Status** monitoring
- **Document Management** with drag & drop upload
- **Natural Language Queries** with AI responses
- **File Type Support** for PDF, TXT, DOCX, MD, HTML
- **Source Attribution** for AI responses
- **Error Handling** with user-friendly messages

## 🏗️ Architecture

### Components
- **HeaderComponent**: Navigation and branding
- **QueryInterfaceComponent**: Main query interface with AI responses
- **DocumentManagerComponent**: File upload and document management
- **SystemStatusComponent**: Real-time system health monitoring

### Services
- **ApiService**: HTTP client for backend communication

### Models
- **Document**: Document metadata and status
- **QueryRequest/Response**: AI query handling
- **SystemStatus**: System health monitoring

## 🛠️ Development

### Prerequisites
- Node.js 18+ 
- npm 8+

### Local Development

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Start development server**:
   ```bash
   npm run serve
   ```

3. **Build for production**:
   ```bash
   npm run build
   ```

4. **Run tests**:
   ```bash
   npm test
   ```

### Docker Development

1. **Build the Docker image**:
   ```bash
   docker build -t ethika-rag-angular .
   ```

2. **Run the container**:
   ```bash
   docker run -p 4200:80 ethika-rag-angular
   ```

## 🎨 Styling

The application uses **Tailwind CSS** with custom components:

- **Primary Colors**: Blue gradient theme
- **Secondary Colors**: Gray scale for text and backgrounds
- **Custom Components**: Buttons, cards, inputs with consistent styling
- **Animations**: Smooth transitions and loading states
- **Responsive**: Mobile-first design approach

### Custom Tailwind Classes
- `.btn-primary`: Primary action buttons
- `.btn-secondary`: Secondary action buttons
- `.btn-danger`: Delete/destructive actions
- `.card`: Content containers
- `.input-field`: Form inputs
- `.select-field`: Dropdown selects

## 🔌 API Integration

The frontend communicates with the RAG backend via REST API:

### Endpoints
- `GET /health` - System health check
- `GET /api/documents` - List all documents
- `POST /api/documents/upload` - Upload new document
- `DELETE /api/documents/{id}` - Delete document
- `POST /api/query` - Submit AI query
- `GET /api/models` - List available AI models

### Error Handling
- Network errors with retry logic
- User-friendly error messages
- Loading states for all async operations
- Form validation and feedback

## 📱 Responsive Design

The application is fully responsive with breakpoints:
- **Mobile**: < 640px
- **Tablet**: 640px - 1024px  
- **Desktop**: > 1024px

## 🚀 Production Deployment

### Docker Production Build
```bash
# Build the production image
docker build -t ethika-rag-angular:latest .

# Run with docker-compose
docker-compose up rag-angular-frontend
```

### Nginx Configuration
The production build includes optimized Nginx configuration:
- Gzip compression
- Static asset caching
- Security headers
- Angular routing support
- API proxy configuration

## 🔧 Configuration

### Environment Variables
- `NODE_ENV`: Production/development mode
- API base URL is configured in `ApiService`

### Build Configuration
- Angular CLI configuration in `angular.json`
- TypeScript configuration in `tsconfig.json`
- Tailwind configuration in `tailwind.config.js`

## 📊 Performance

### Optimizations
- **Lazy Loading**: Components loaded on demand
- **Tree Shaking**: Unused code elimination
- **Bundle Splitting**: Optimized chunk loading
- **Image Optimization**: Compressed assets
- **Caching**: Static asset caching headers

### Bundle Analysis
```bash
# Analyze bundle size
npm run build -- --stats-json
npx webpack-bundle-analyzer dist/ethika-rag-frontend/stats.json
```

## 🧪 Testing

### Unit Tests
```bash
npm test
```

### E2E Tests
```bash
npm run e2e
```

## 📝 Code Style

- **TypeScript**: Strict mode enabled
- **ESLint**: Code quality and consistency
- **Prettier**: Code formatting
- **Angular Style Guide**: Official Angular conventions

## 🔒 Security

### Security Features
- **CSP Headers**: Content Security Policy
- **XSS Protection**: Cross-site scripting prevention
- **CSRF Protection**: Cross-site request forgery prevention
- **Input Validation**: Client-side validation
- **Secure Headers**: Security-focused HTTP headers

## 📈 Monitoring

### Health Checks
- Docker health check endpoint
- System status monitoring
- Real-time service status updates

### Logging
- Structured logging with timestamps
- Error tracking and reporting
- Performance monitoring

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

---

**Built with ❤️ for Ethika RAG System**
