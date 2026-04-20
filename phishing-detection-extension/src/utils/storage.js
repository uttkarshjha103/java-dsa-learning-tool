/**
 * Storage Utility
 * Wrapper for Chrome storage API with Promise support
 */

class StorageManager {
  /**
   * Get value from local storage
   */
  static getLocal(key) {
    return new Promise((resolve) => {
      chrome.storage.local.get([key], (result) => {
        resolve(result[key]);
      });
    });
  }

  /**
   * Set value in local storage
   */
  static setLocal(key, value) {
    return new Promise((resolve) => {
      chrome.storage.local.set({ [key]: value }, resolve);
    });
  }

  /**
   * Remove value from local storage
   */
  static removeLocal(key) {
    return new Promise((resolve) => {
      chrome.storage.local.remove([key], resolve);
    });
  }

  /**
   * Clear all local storage
   */
  static clearLocal() {
    return new Promise((resolve) => {
      chrome.storage.local.clear(resolve);
    });
  }

  /**
   * Get value from sync storage
   */
  static getSync(key) {
    return new Promise((resolve) => {
      chrome.storage.sync.get([key], (result) => {
        resolve(result[key]);
      });
    });
  }

  /**
   * Set value in sync storage
   */
  static setSync(key, value) {
    return new Promise((resolve) => {
      chrome.storage.sync.set({ [key]: value }, resolve);
    });
  }

  /**
   * Remove value from sync storage
   */
  static removeSync(key) {
    return new Promise((resolve) => {
      chrome.storage.sync.remove([key], resolve);
    });
  }

  /**
   * Clear all sync storage
   */
  static clearSync() {
    return new Promise((resolve) => {
      chrome.storage.sync.clear(resolve);
    });
  }

  /**
   * Get multiple values from local storage
   */
  static getLocalMultiple(keys) {
    return new Promise((resolve) => {
      chrome.storage.local.get(keys, resolve);
    });
  }

  /**
   * Set multiple values in local storage
   */
  static setLocalMultiple(items) {
    return new Promise((resolve) => {
      chrome.storage.local.set(items, resolve);
    });
  }

  /**
   * Get all local storage
   */
  static getAllLocal() {
    return new Promise((resolve) => {
      chrome.storage.local.get(null, resolve);
    });
  }

  /**
   * Get all sync storage
   */
  static getAllSync() {
    return new Promise((resolve) => {
      chrome.storage.sync.get(null, resolve);
    });
  }
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { StorageManager };
}
