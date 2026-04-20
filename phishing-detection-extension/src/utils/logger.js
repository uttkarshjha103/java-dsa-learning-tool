/**
 * Logger Utility
 * Centralized logging for the extension
 */

const LOG_LEVELS = {
  DEBUG: 0,
  INFO: 1,
  WARN: 2,
  ERROR: 3
};

const LEVEL_NAMES = {
  0: 'DEBUG',
  1: 'INFO',
  2: 'WARN',
  3: 'ERROR'
};

class Logger {
  constructor(name, level = LOG_LEVELS.INFO) {
    this.name = name;
    this.level = level;
    this.logs = [];
    this.maxLogs = 100;
  }

  /**
   * Log message
   */
  log(level, message, data = null) {
    if (level < this.level) return;

    const timestamp = new Date().toISOString();
    const levelName = LEVEL_NAMES[level];
    const logEntry = {
      timestamp,
      level: levelName,
      name: this.name,
      message,
      data
    };

    // Store in memory
    this.logs.push(logEntry);
    if (this.logs.length > this.maxLogs) {
      this.logs.shift();
    }

    // Console output
    const prefix = `[${timestamp}] [${levelName}] [${this.name}]`;
    switch (level) {
      case LOG_LEVELS.DEBUG:
        console.debug(prefix, message, data);
        break;
      case LOG_LEVELS.INFO:
        console.info(prefix, message, data);
        break;
      case LOG_LEVELS.WARN:
        console.warn(prefix, message, data);
        break;
      case LOG_LEVELS.ERROR:
        console.error(prefix, message, data);
        break;
    }

    // Store in Chrome storage
    this.storeLog(logEntry);
  }

  /**
   * Debug level logging
   */
  debug(message, data) {
    this.log(LOG_LEVELS.DEBUG, message, data);
  }

  /**
   * Info level logging
   */
  info(message, data) {
    this.log(LOG_LEVELS.INFO, message, data);
  }

  /**
   * Warn level logging
   */
  warn(message, data) {
    this.log(LOG_LEVELS.WARN, message, data);
  }

  /**
   * Error level logging
   */
  error(message, data) {
    this.log(LOG_LEVELS.ERROR, message, data);
  }

  /**
   * Store log in Chrome storage
   */
  storeLog(logEntry) {
    if (typeof chrome !== 'undefined' && chrome.storage) {
      chrome.storage.local.get(['extensionLogs'], (result) => {
        const logs = result.extensionLogs || [];
        logs.push(logEntry);
        
        // Keep only recent logs
        if (logs.length > 500) {
          logs.shift();
        }
        
        chrome.storage.local.set({ extensionLogs: logs });
      });
    }
  }

  /**
   * Get all logs
   */
  getLogs() {
    return this.logs;
  }

  /**
   * Clear logs
   */
  clearLogs() {
    this.logs = [];
    if (typeof chrome !== 'undefined' && chrome.storage) {
      chrome.storage.local.set({ extensionLogs: [] });
    }
  }
}

/**
 * Create logger instance
 */
function createLogger(name, level = LOG_LEVELS.INFO) {
  return new Logger(name, level);
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { Logger, createLogger, LOG_LEVELS };
}
