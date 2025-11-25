# Production Deployment Guide

## Overview
This guide covers deploying the AI Commerce SaaS Platform to production with best practices for scalability, security, and reliability.

## Prerequisites

### Required Services
1. **MongoDB Atlas** (or self-hosted MongoDB cluster)
   - Minimum: M10 cluster for production
   - Recommended: M30+ for 10K+ users
   - Enable point-in-time recovery
   - Configure automated backups

2. **Redis** (for caching and rate limiting)
   - Redis Cloud or AWS ElastiCache
   - Minimum: 1GB memory
   - Enable persistence (AOF + RDB)

3. **Object Storage**
   - AWS S3, Google Cloud Storage, or compatible
   - For product images, PDFs, digital products
   - Configure CDN (CloudFront, CloudFlare)

4. **Email Service**
   - SendGrid (recommended)
   - AWS SES
   - Or SMTP provider

5. **External APIs**
   - Groq API (for AI processing)
   - Google Cloud Vision (for image analysis)
   - Stripe (for payments)
   - Razorpay (for Indian payments)

## Environment Configuration

### Critical Environment Variables

```bash
# Application
ENVIRONMENT=production
SECRET_KEY=<generate-strong-key>
CORS_ORIGINS=https://yourdomain.com

# Database
MONGO_URL=mongodb+srv://user:pass@cluster.mongodb.net
DB_NAME=ai_commerce_prod
REDIS_URL=redis://user:pass@host:6379/0

# AI Services
GROQ_API_KEY=<your-groq-key>
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json

# Payments
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
RAZORPAY_KEY_ID=rzp_live_...
RAZORPAY_KEY_SECRET=<secret>
RAZORPAY_WEBHOOK_SECRET=<secret>

# Email
EMAIL_PROVIDER=sendgrid  # or smtp, ses, console
SENDGRID_API_KEY=SG...
# OR for SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=<email>
SMTP_PASSWORD=<password>
# OR for AWS SES
AWS_SES_REGION=us-east-1
AWS_SES_ACCESS_KEY=<key>
AWS_SES_SECRET_KEY=<secret>

# Storage
AWS_ACCESS_KEY_ID=<key>
AWS_SECRET_ACCESS_KEY=<secret>
AWS_S3_BUCKET=ai-commerce-uploads
AWS_REGION=us-east-1

# Monitoring (optional)
SENTRY_DSN=<sentry-dsn>
NEW_RELIC_LICENSE_KEY=<key>
```

## Deployment Architecture

### Recommended Setup for 10K+ Users

```
┌─────────────────────────────────────────────────────┐
│                    Load Balancer                     │
│              (AWS ALB / nginx / HAProxy)             │
└────────────┬────────────────────────────────────────┘
             │
    ┌────────┴────────┐
    │                 │
┌───▼────┐      ┌────▼───┐
│ API    │      │ API    │
│ Server │      │ Server │
│ (x3+)  │      │ (x3+)  │
└───┬────┘      └────┬───┘
    │                │
    └────────┬───────┘
             │
    ┌────────┴────────┐
    │                 │
┌───▼──────┐    ┌────▼─────┐
│ MongoDB  │    │  Redis   │
│ Cluster  │    │  Cluster │
│ (Replica │    │ (Master/ │
│   Set)   │    │  Replica)│
└──────────┘    └──────────┘
```

### Container Orchestration

#### Docker Compose (Simple Deployment)
```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    image: ai-commerce-backend:latest
    replicas: 3
    environment:
      - MONGO_URL=${MONGO_URL}
      - REDIS_URL=${REDIS_URL}
      - SECRET_KEY=${SECRET_KEY}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/api/monitoring/health/ready"]
      interval: 30s
      timeout: 10s
      retries: 3
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 1G
  
  frontend:
    build: ./frontend
    image: ai-commerce-frontend:latest
    environment:
      - REACT_APP_BACKEND_URL=${BACKEND_URL}
    
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
```

#### Kubernetes (Recommended for Scale)
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-commerce-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-commerce-backend
  template:
    metadata:
      labels:
        app: ai-commerce-backend
    spec:
      containers:
      - name: backend
        image: ai-commerce-backend:latest
        ports:
        - containerPort: 8001
        env:
        - name: MONGO_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: mongo-url
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /api/monitoring/health/live
            port: 8001
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/monitoring/health/ready
            port: 8001
          initialDelaySeconds: 5
          periodSeconds: 5
```

## Database Setup

### MongoDB Indexes
```javascript
// Users collection
db.users.createIndex({ email: 1 }, { unique: true })
db.users.createIndex({ api_key: 1 })
db.users.createIndex({ subscription_tier: 1 })
db.users.createIndex({ created_at: -1 })

// Products collection
db.products.createIndex({ user_id: 1, status: 1 })
db.products.createIndex({ user_id: 1, created_at: -1 })
db.products.createIndex({ "metadata.keywords": 1 })
db.products.createIndex({ ai_readiness_score: -1 })

// Micro stores
db.micro_stores.createIndex({ slug: 1 }, { unique: true })
db.micro_stores.createIndex({ user_id: 1 })
db.micro_stores.createIndex({ product_id: 1 })

// Orders
db.orders.createIndex({ user_id: 1, created_at: -1 })
db.orders.createIndex({ customer_email: 1 })
db.orders.createIndex({ status: 1 })
db.orders.createIndex({ payment_id: 1 })

// Audit logs
db.audit_logs.createIndex({ timestamp: -1 })
db.audit_logs.createIndex({ user_id: 1, timestamp: -1 })
db.audit_logs.createIndex({ action: 1, timestamp: -1 })
```

### Data Retention Policy
```javascript
// TTL index for audit logs (keep for 90 days)
db.audit_logs.createIndex(
  { "timestamp": 1 },
  { expireAfterSeconds: 7776000 }  // 90 days
)

// Archive old data
// Run monthly job to archive orders older than 1 year
```

## Monitoring & Observability

### Health Check Endpoints
- **Liveness**: `/api/monitoring/health/live` - Is the service running?
- **Readiness**: `/api/monitoring/health/ready` - Can it handle traffic?
- **Detailed Health**: `/api/monitoring/health` - Full health status

### Metrics
- **Application Metrics**: `/api/monitoring/metrics`
- **Prometheus Format**: `/api/monitoring/metrics/prometheus`

### Recommended Monitoring Stack
1. **Prometheus** - Metrics collection
2. **Grafana** - Dashboards and visualization
3. **Alertmanager** - Alert routing
4. **ELK Stack** - Log aggregation (Elasticsearch, Logstash, Kibana)
5. **Sentry** - Error tracking

### Key Metrics to Monitor
- Request rate and latency (p50, p95, p99)
- Error rate (4xx, 5xx)
- Database connection pool usage
- Redis hit/miss ratio
- AI API call latency and success rate
- Payment processing success rate
- Active user count
- Webhook delivery success rate
- Queue depth (if using background jobs)
- System resources (CPU, memory, disk)

### Alerting Rules
```yaml
# Example Prometheus alerts
groups:
  - name: api_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_errors_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
      
      - alert: SlowResponseTime
        expr: http_response_time_ms > 2000
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "API response time above 2 seconds"
      
      - alert: DatabaseDown
        expr: database_status != 1
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database connection lost"
```

## Security Hardening

### API Security
1. **Rate Limiting**
   - Implemented per subscription tier
   - Additional rate limiting at load balancer level
   - IP-based rate limiting for unauthenticated endpoints

2. **Authentication**
   - JWT with short expiration (15 minutes)
   - Refresh tokens with rotation
   - API key authentication for public API
   - Webhook signature verification

3. **Input Validation**
   - Pydantic models for all inputs
   - File size and type validation
   - SQL injection prevention (using ODM)
   - XSS protection

4. **HTTPS Only**
   - Force HTTPS redirect
   - HSTS headers
   - Certificate pinning (optional)

5. **Security Headers**
   - X-Content-Type-Options: nosniff
   - X-Frame-Options: DENY
   - X-XSS-Protection: 1; mode=block
   - Content-Security-Policy
   - Strict-Transport-Security

### Data Protection
1. **Encryption at Rest**
   - MongoDB encryption
   - S3 bucket encryption
   - Redis encryption (if sensitive data cached)

2. **Encryption in Transit**
   - TLS 1.2+ only
   - Strong cipher suites
   - Certificate rotation

3. **Secrets Management**
   - Use environment variables
   - Never commit secrets to git
   - Use AWS Secrets Manager / HashiCorp Vault
   - Rotate secrets regularly

4. **Backup & Recovery**
   - Daily automated backups
   - Point-in-time recovery enabled
   - Test restore procedures monthly
   - Offsite backup replication

## Performance Optimization

### Caching Strategy
1. **Application Level** (Redis)
   - AI generation results (24 hours)
   - Product data (5 minutes)
   - User session data
   - Rate limit counters

2. **CDN Caching**
   - Static assets (max-age: 1 year)
   - Product images (max-age: 1 day)
   - Public store pages (max-age: 5 minutes)

3. **Database Query Optimization**
   - Proper indexing
   - Connection pooling
   - Query result caching
   - Avoid N+1 queries

### Load Testing
```bash
# Install k6
# Create load test script
k6 run --vus 100 --duration 30s load-test.js

# Target: 10,000+ concurrent users
# Expected metrics:
# - p95 response time < 500ms
# - p99 response time < 1000ms
# - Error rate < 0.1%
# - Throughput: 10,000+ requests/second
```

### Auto-scaling Configuration
```yaml
# Kubernetes HPA
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ai-commerce-backend
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

## Disaster Recovery

### Backup Strategy
1. **Database Backups**
   - Automated daily full backups
   - Hourly incremental backups
   - Point-in-time recovery enabled
   - Retain for 30 days
   - Test restore monthly

2. **File Storage Backups**
   - S3 versioning enabled
   - Cross-region replication
   - Lifecycle policies for cost optimization

3. **Configuration Backups**
   - Environment variables documented
   - Infrastructure as Code (Terraform/CloudFormation)
   - Version control for all configs

### Recovery Plan
1. **Database Failure**
   - Automatic failover to replica (< 30 seconds)
   - Manual restore from backup (< 1 hour)

2. **Application Failure**
   - Auto-restart unhealthy containers
   - Rolling update with zero downtime
   - Rollback to previous version (< 5 minutes)

3. **Complete Region Failure**
   - Failover to secondary region (< 15 minutes)
   - DNS update to secondary
   - Data sync from backups

### RTO & RPO Targets
- **Recovery Time Objective (RTO)**: 1 hour
- **Recovery Point Objective (RPO)**: 1 hour
- **High Priority Services RTO**: 15 minutes

## Cost Optimization

### Estimated Monthly Costs (10K users)
```
Infrastructure:
- Kubernetes Cluster (3 nodes): $200-400
- MongoDB Atlas M30: $180
- Redis Cloud (5GB): $45
- S3 Storage (1TB): $23
- CloudFront CDN: $50-100
- Load Balancer: $20

External Services:
- Groq API: $200-500 (varies by usage)
- Google Cloud Vision: $100-300
- Stripe fees: 2.9% + $0.30 per transaction
- SendGrid: $15-100

Total: ~$900-1,800/month base + variable costs
```

### Cost Optimization Tips
1. **Right-size your resources** - Monitor and adjust
2. **Use spot instances** for non-critical workloads
3. **Implement aggressive caching** to reduce API calls
4. **Use CDN** to reduce bandwidth costs
5. **Archive old data** to cheaper storage tiers
6. **Reserved instances** for predictable workloads

## Compliance & Legal

### GDPR Compliance
- User data export functionality
- Right to deletion
- Consent management
- Data processing agreements
- Privacy policy

### PCI DSS (if storing card data)
- Never store full card numbers
- Use Stripe/Razorpay for payment processing
- Maintain PCI compliance documentation

### SOC 2 Considerations
- Access controls and audit logs
- Encryption at rest and in transit
- Incident response plan
- Vendor risk management

## Go-Live Checklist

### Pre-Launch
- [ ] All environment variables configured
- [ ] Database indexes created
- [ ] SSL certificates installed
- [ ] DNS configured
- [ ] Monitoring and alerts set up
- [ ] Backup and recovery tested
- [ ] Load testing completed
- [ ] Security audit performed
- [ ] Documentation completed
- [ ] Support team trained

### Launch Day
- [ ] Database migrations run
- [ ] Application deployed
- [ ] Health checks passing
- [ ] Smoke tests completed
- [ ] Monitoring dashboards live
- [ ] Support team on standby
- [ ] Rollback plan ready

### Post-Launch
- [ ] Monitor error rates and performance
- [ ] Review and respond to user feedback
- [ ] Scale resources as needed
- [ ] Fine-tune alerts and thresholds
- [ ] Document any issues and resolutions

## Maintenance & Operations

### Regular Tasks
**Daily**
- Check error logs
- Review monitoring dashboards
- Verify backup completion
- Check webhook delivery success rate

**Weekly**
- Review performance metrics
- Check resource utilization
- Security patch updates
- Database optimization

**Monthly**
- Capacity planning review
- Cost optimization review
- Test disaster recovery procedures
- Security audit
- Performance optimization

**Quarterly**
- Major version updates
- Load testing
- Security penetration testing
- Architecture review

## Troubleshooting

### Common Issues

#### High Memory Usage
```bash
# Check memory usage
kubectl top pods

# Scale up if needed
kubectl scale deployment backend --replicas=5

# Check for memory leaks
# Review application logs
# Profile Python application
```

#### Slow Database Queries
```javascript
// Enable MongoDB profiling
db.setProfilingLevel(1, { slowms: 100 })

// View slow queries
db.system.profile.find().limit(10).sort({ ts: -1 })

// Add missing indexes
db.collection.createIndex({ field: 1 })
```

#### Failed Webhooks
```bash
# Check webhook logs
grep "webhook" /var/log/app.log

# Verify webhook secrets
# Check network connectivity
# Review retry logic
```

## Support & Resources

- **Documentation**: https://docs.yourapp.com
- **Status Page**: https://status.yourapp.com
- **Support**: support@yourapp.com
- **Emergency**: on-call team via PagerDuty
