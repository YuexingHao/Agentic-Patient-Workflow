# Novitas Health Concierge

A comprehensive, HIPAA-compliant healthcare concierge platform that provides AI-powered health assistance, provider management, wellness tracking, and medical history management. Built with modern web technologies and enterprise-grade security.

## 🏥 Overview

Novitas Health Concierge is a full-stack healthcare application designed to provide personalized health assistance through AI-powered chat, comprehensive wellness tracking, secure medical history management, and seamless provider integration. The platform prioritizes user privacy, data security, and HIPAA compliance while delivering an intuitive healthcare experience.

### Key Features

- **🤖 AI-Powered Health Assistant** - Intelligent chat system with healthcare-specific knowledge
- **📊 Comprehensive Wellness Tracking** - Sleep, activity, nutrition, mood, and vital signs monitoring
- **📋 Medical History Management** - Secure storage and timeline visualization of medical records
- **👥 Provider Integration** - Healthcare provider search and appointment management
- **✅ Task Management** - AI-generated health-related tasks and reminders
- **🔐 Enterprise Security** - Role-based access control, audit logging, and HIPAA compliance
- **📱 Admin Dashboard** - Comprehensive administrative tools and analytics

## 🚀 Quick Start

### Prerequisites

- **Node.js** 18+
- **MongoDB** 6.0+
- **Auth0** account
- **OpenAI API** key

### Installation

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd novitas-v1
   ```

2. **Install dependencies**

   ```bash
   npm install
   ```

3. **Set up environment variables**

   ```bash
   cp .env.example .env.local
   # Edit .env.local with your configuration
   ```

4. **Configure external services**
   - Set up Auth0 (see [AUTH0_SETUP.md](AUTH0_SETUP.md))
   - Configure OpenAI API for chat features
   - Set up MongoDB database

5. **Initialize the database**

   ```bash
   npm run seed
   ```

6. **Start the development server**

   ```bash
   npm run dev
   ```

7. **Access the application**
   - Open [http://localhost:3000](http://localhost:3000)
   - Login with seeded test account or create new account

## 🏗️ Architecture

### Technology Stack

- **Frontend**: Next.js 15, React 19, TypeScript, Tailwind CSS 4
- **Backend**: Next.js API Routes, MongoDB with Mongoose ODM
- **Authentication**: Auth0 with custom RBAC implementation
- **AI Integration**: OpenAI GPT-4 Turbo for healthcare assistance
- **Database**: MongoDB with comprehensive indexing and optimization
- **UI Components**: Radix UI primitives, Lucide React icons
- **Forms**: React Hook Form with Zod validation
- **Notifications**: Sonner toast notifications
- **Charts**: Recharts for data visualization
- **Email**: Resend for transactional emails

### Project Structure

```
novitas-v1/
├── src/
│   ├── app/                    # Next.js App Router
│   │   ├── api/               # API routes with comprehensive endpoints
│   │   │   ├── admin/         # Admin management endpoints
│   │   │   ├── auth/          # Auth0 authentication routes
│   │   │   ├── chat/          # AI chat system endpoints
│   │   │   ├── providers/     # Healthcare provider management
│   │   │   ├── tasks/         # Task management and AI generation
│   │   │   ├── wellness/      # Wellness tracking endpoints
│   │   │   └── medical-history/ # Medical records management
│   │   ├── admin/             # Admin dashboard pages
│   │   ├── concierge/         # Main AI chat interface
│   │   ├── wellness/          # Wellness tracking pages
│   │   ├── providers/         # Provider search and management
│   │   └── settings/          # User settings and preferences
│   ├── features/              # Feature-specific components
│   │   ├── chat/              # AI chat system components
│   │   ├── wellness/          # Wellness tracking components
│   │   └── medical-history/   # Medical history components
│   ├── components/            # Shared UI components and error boundaries
│   ├── lib/                   # Utilities, services, and configurations
│   ├── models/                # MongoDB/Mongoose data models
│   ├── types/                 # TypeScript type definitions
│   └── scripts/               # Database seeding and management
├── docs/                      # Comprehensive documentation
├── AUTH0_SETUP.md            # Auth0 configuration guide
└── README.md                 # This file
```

## 🔧 Configuration

### Environment Variables

Create a `.env.local` file with the following variables:

```bash
# Auth0 Configuration
AUTH0_ISSUER_BASE_URL=https://your-tenant.auth0.com
AUTH0_CLIENT_ID=your-client-id
AUTH0_CLIENT_SECRET=your-client-secret
AUTH0_BASE_URL=http://localhost:3000
AUTH0_COOKIE_SECRET=your-secure-cookie-secret
AUTH0_SESSION_ROLLING_DURATION=3600
AUTH0_SESSION_ABSOLUTE_DURATION=86400
AUTH0_SESSION_AUTO_REFRESH=true

# Database Configuration
MONGODB_URI=mongodb://localhost:27017/novitas
MONGODB_MAX_POOL_SIZE=10
MONGODB_MIN_POOL_SIZE=2

# OpenAI Configuration
OPENAI_API_KEY=your-openai-api-key

# Email Configuration (Resend)
RESEND_API_KEY=your-resend-api-key

# Application Settings
NODE_ENV=development
```

### Database Setup

The application uses MongoDB with comprehensive data models:

- **UserProfile** - User authentication and profile data
- **ChatHistory** - AI chat sessions and message history
- **Task** - Health-related tasks and reminders
- **WellnessEntry** - Wellness tracking data
- **MedicalHistory** - Medical records and documents

### Seeding and Initialization

```bash
# Initialize database with test data
npm run seed

# Create admin user
npm run create-admin

# Seed specific data types
npm run seed:chat
npm run seed:tasks
npm run seed:wellness

# Reset database
npm run drop-db
npm run reseed
```

## 🚀 Available Scripts

```bash
# Development
npm run dev          # Start development server
npm run build        # Build for production
npm run start        # Start production server

# Database Management
npm run seed         # Seed database with sample data
npm run seed:no-clear # Seed without clearing existing data
npm run seed:prod    # Production seeding
npm run reseed       # Complete database reseeding
npm run drop-db      # Drop all database collections
npm run create-admin # Create admin user

# Specialized Seeding
npm run seed:chat    # Seed chat history data
npm run seed:tasks   # Seed task data
npm run seed:wellness # Seed wellness data

# Code Quality
npm run lint         # Run ESLint
npm run lint:fix     # Fix ESLint errors
npm run format       # Format code with Prettier
npm run clear-cache  # Clear Next.js cache

# Database Migrations
npm run migrate:roles # Migrate user roles
npm run migrate:tasks # Migrate task data
```

## 🔐 Security & Compliance

### HIPAA Compliance

- **Data Encryption**: All PHI encrypted at rest and in transit
- **Access Controls**: Role-based permissions and user authentication
- **Audit Logging**: Complete activity tracking for compliance
- **Data Retention**: Minimum 7-year retention for medical records
- **Secure Disposal**: Proper data deletion procedures

### Security Features

- **Authentication**: Auth0 with multi-factor authentication support
- **Authorization**: Role-based access control (USER, ADMIN, SUPERADMIN)
- **Session Management**: Secure session handling with auto-refresh
- **Input Validation**: Comprehensive validation with Zod schemas
- **Error Handling**: Secure error responses without data leakage
- **Rate Limiting**: API rate limiting and abuse prevention

### User Roles

- **USER**: Standard user with access to personal health data
- **ADMIN**: Organization-level administration capabilities
- **SUPERADMIN**: Full system access and configuration

## 🤖 AI-Powered Features

### Chat System

- **Healthcare Assistant**: AI-powered health guidance and information
- **Session Management**: Persistent chat sessions with history
- **Context Awareness**: Maintains conversation context and user history
- **Safety Guidelines**: Built-in medical disclaimers and safety protocols

### Task Generation

- **AI-Generated Tasks**: Automatic health-related task creation
- **Smart Categorization**: Intelligent task organization
- **Due Date Management**: Automated scheduling and reminders
- **Progress Tracking**: Task completion and status management

## 📊 Wellness Tracking

### Health Categories

- **Sleep Tracking**: Duration, quality, and sleep hygiene
- **Activity Monitoring**: Steps, exercise, and physical activity
- **Nutrition Logging**: Food intake, calories, and hydration
- **Mental Health**: Mood tracking and stress assessment
- **Vital Signs**: Blood pressure, heart rate, temperature
- **Medication**: Adherence tracking and reminders

### Data Visualization

- **Trend Analysis**: Historical data visualization
- **Goal Tracking**: Progress toward health objectives
- **Comparative Analytics**: Period-over-period comparisons
- **Export Capabilities**: Data export in multiple formats

## 📋 Medical History Management

### Features

- **Document Storage**: Secure medical document upload and storage
- **Timeline Visualization**: Chronological medical event display
- **Provider Integration**: Healthcare provider information management
- **Family History**: Genetic and hereditary condition tracking
- **Allergy Management**: Comprehensive allergy documentation

### Compliance

- **HIPAA Standards**: Full compliance with healthcare privacy regulations
- **Data Retention**: 7-year minimum retention for medical records
- **Access Controls**: Granular permissions for sensitive data
- **Audit Trail**: Complete access and modification logging

## 👥 Provider Management

### Features

- **Provider Search**: Comprehensive healthcare provider directory
- **Appointment Scheduling**: Integrated appointment management
- **Provider Profiles**: Detailed provider information and specialties
- **Location Services**: Geographic provider search and mapping
- **Integration Ready**: EHR system integration capabilities

## 🔧 Admin Dashboard

### Capabilities

- **User Management**: Comprehensive user administration
- **Analytics Dashboard**: System performance and usage metrics
- **Background Jobs**: Automated task management and monitoring
- **System Health**: Real-time system monitoring and alerts
- **Configuration Management**: System settings and feature flags

### Monitoring

- **Performance Metrics**: Application and database performance
- **Error Tracking**: Comprehensive error monitoring and reporting
- **User Analytics**: Engagement and usage pattern analysis
- **Security Monitoring**: Access control and security event tracking

## 🛠️ Development

### Code Quality

- **TypeScript**: Full type safety across the application
- **ESLint**: Comprehensive code linting and style enforcement
- **Prettier**: Automated code formatting
- **Husky**: Git hooks for pre-commit validation
- **Commit Lint**: Conventional commit message enforcement

### Testing

```bash
# Run all tests
npm run test

# Run specific test suites
npm run test:unit
npm run test:integration
npm run test:e2e

# Test coverage
npm run test:coverage
```

### Error Handling

- **Error Boundaries**: React error boundaries with feature-specific theming
- **Global Error Handling**: Comprehensive error catching and reporting
- **User-Friendly Messages**: Clear error messages with recovery options
- **Error Reporting**: Automatic error reporting and analytics

## 📚 Documentation

### Component Documentation

- **[Chat System](src/features/chat/CHAT_SETUP.md)** - AI-powered healthcare chat
- **[Wellness Tracking](src/features/wellness/WELLNESS_SETUP.md)** - Health monitoring system
- **[Medical History](src/features/medical-history/MEDICAL_HISTORY_SETUP.md)** - Medical records management
- **[Provider Management](src/app/api/providers/PROVIDER_SETUP.md)** - Healthcare provider integration
- **[Task Management](src/app/api/tasks/TASK_SETUP.md)** - AI-powered task generation
- **[Admin Dashboard](src/app/admin/ADMIN_SETUP.md)** - Administrative tools and analytics
- **[Authentication](docs/AUTHENTICATION.md)** - User authentication and authorization
- **[Database Setup](src/scripts/DATABASE_SETUP.md)** - Database initialization and management
- **[Error Handling](src/components/ERROR_HANDLING_SETUP.md)** - Error boundaries and reporting
- **[Auth0 Setup](AUTH0_SETUP.md)** - Authentication provider configuration

### API Documentation

The application provides comprehensive REST API endpoints:

- **Authentication**: `/api/auth/*` - Auth0 integration endpoints
- **Chat**: `/api/chat` - AI chat system
- **Tasks**: `/api/tasks` - Task management and AI generation
- **Wellness**: `/api/wellness` - Wellness data management
- **Medical History**: `/api/medical-history` - Medical records
- **Providers**: `/api/providers` - Healthcare provider management
- **Admin**: `/api/admin/*` - Administrative endpoints

## 🚀 Deployment

### Production Considerations

1. **Environment Configuration**
   - Set `NODE_ENV=production`
   - Configure production database
   - Set up production Auth0 application
   - Configure production OpenAI API

2. **Security**
   - Generate secure cookie secrets
   - Configure HTTPS
   - Set up proper CORS policies
   - Enable security headers

3. **Performance**
   - Configure CDN for static assets
   - Set up database connection pooling
   - Enable caching strategies
   - Configure monitoring and alerting

### Deployment Options

- **Vercel**: Optimized for Next.js applications
- **AWS**: Comprehensive cloud infrastructure
- **Azure**: Enterprise cloud platform
- **Docker**: Containerized deployment

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow TypeScript best practices
- Maintain comprehensive test coverage
- Update documentation for new features
- Follow conventional commit messages
- Ensure HIPAA compliance for healthcare features

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

For detailed information about each component, refer to the specific setup guides:

- **Chat System**: [CHAT_SETUP.md](src/features/chat/CHAT_SETUP.md)
- **Wellness Tracking**: [WELLNESS_SETUP.md](src/features/wellness/WELLNESS_SETUP.md)
- **Medical History**: [MEDICAL_HISTORY_SETUP.md](src/features/medical-history/MEDICAL_HISTORY_SETUP.md)
- **Provider Management**: [PROVIDER_SETUP.md](src/app/api/providers/PROVIDER_SETUP.md)
- **Task Management**: [TASK_SETUP.md](src/app/api/tasks/TASK_SETUP.md)
- **Admin Dashboard**: [ADMIN_SETUP.md](src/app/admin/ADMIN_SETUP.md)
- **Authentication**: [AUTHENTICATION.md](docs/AUTHENTICATION.md)
- **Database Setup**: [DATABASE_SETUP.md](src/scripts/DATABASE_SETUP.md)
- **Error Handling**: [ERROR_HANDLING_SETUP.md](src/components/ERROR_HANDLING_SETUP.md)
- **Auth0 Setup**: [AUTH0_SETUP.md](AUTH0_SETUP.md)

For technical support or questions, please refer to the comprehensive documentation provided in each component's setup guide.
