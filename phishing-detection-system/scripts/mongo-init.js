// MongoDB initialization script
// This script runs when the container is first created

db = db.getSiblingDB('phishing_detection');

// Create collections with validation
db.createCollection('url_analyses', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['url', 'verdict', 'timestamp'],
      properties: {
        url: {
          bsonType: 'string',
          description: 'URL that was analyzed'
        },
        verdict: {
          enum: ['PHISHING', 'LEGITIMATE', 'SUSPICIOUS'],
          description: 'Detection verdict'
        },
        confidence: {
          bsonType: 'double',
          minimum: 0,
          maximum: 1,
          description: 'Confidence score'
        },
        timestamp: {
          bsonType: 'date',
          description: 'Analysis timestamp'
        }
      }
    }
  }
});

db.createCollection('email_analyses', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['sender', 'subject', 'verdict', 'timestamp'],
      properties: {
        sender: {
          bsonType: 'string',
          description: 'Email sender'
        },
        subject: {
          bsonType: 'string',
          description: 'Email subject'
        },
        verdict: {
          enum: ['PHISHING', 'LEGITIMATE', 'SUSPICIOUS'],
          description: 'Detection verdict'
        },
        timestamp: {
          bsonType: 'date',
          description: 'Analysis timestamp'
        }
      }
    }
  }
});

db.createCollection('user_feedback');
db.createCollection('threat_indicators');
db.createCollection('domain_reputation');
db.createCollection('phishing_campaigns');

// Create indexes for performance
db.url_analyses.createIndex({ url: 1 });
db.url_analyses.createIndex({ timestamp: -1 });
db.url_analyses.createIndex({ verdict: 1 });
db.url_analyses.createIndex({ 'domain': 1 });

db.email_analyses.createIndex({ sender: 1 });
db.email_analyses.createIndex({ timestamp: -1 });
db.email_analyses.createIndex({ verdict: 1 });

db.user_feedback.createIndex({ scanId: 1 });
db.user_feedback.createIndex({ timestamp: -1 });

db.threat_indicators.createIndex({ indicator: 1 }, { unique: true });
db.threat_indicators.createIndex({ source: 1 });
db.threat_indicators.createIndex({ timestamp: -1 });

db.domain_reputation.createIndex({ domain: 1 }, { unique: true });
db.domain_reputation.createIndex({ lastUpdated: -1 });

db.phishing_campaigns.createIndex({ campaignId: 1 }, { unique: true });
db.phishing_campaigns.createIndex({ domains: 1 });

print('MongoDB initialization completed successfully');
