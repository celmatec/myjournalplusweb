/**
 * MyJournal+ Official Release Configuration
 * -----------------------------------------
 * Replace the placeholder values below when you publish real GitHub releases.
 * All download buttons on the Updates page read from this file.
 *
 * IMPORTANT:
 * - Do NOT invent working download URLs.
 * - Leave placeholders as-is until real release assets exist.
 * - When a URL is still a placeholder, the UI shows "Coming Soon" and disables the button.
 */
(function (global) {
  'use strict';

  const PLACEHOLDER = {
    ANDROID: '[ANDROID_GITHUB_RELEASE_URL]',
    WINDOWS: '[WINDOWS_GITHUB_RELEASE_URL]'
  };

  const config = {
    // ---- Android ----
    ANDROID_RELEASE_URL: PLACEHOLDER.ANDROID,
    ANDROID_VERSION: '[ANDROID_VERSION]',
    ANDROID_RELEASE_DATE: '[ANDROID_RELEASE_DATE]',
    ANDROID_SIZE: '[ANDROID_SIZE]',
    ANDROID_MIN_OS: 'Android 8.0+',
    ANDROID_NOTES: 'Latest Android build with journaling, mood tracking, PIN lock and cross-device sync.',

    // ---- Windows ----
    WINDOWS_RELEASE_URL: PLACEHOLDER.WINDOWS,
    WINDOWS_VERSION: '[WINDOWS_VERSION]',
    WINDOWS_RELEASE_DATE: '[WINDOWS_RELEASE_DATE]',
    WINDOWS_SIZE: '[WINDOWS_SIZE]',
    WINDOWS_REQUIREMENTS: 'Windows 10 or later (x64)',
    WINDOWS_NOTES: 'Native Windows installer for MyJournal+. Full journaling experience with local convenience and account sync.',

    // ---- Web / PWA ----
    WEB_APP_URL: 'https://myjournalplus.com/',
    PWA_SUPPORTED: true,

    // Helpers
    isPlaceholder: function (url) {
      return !url || url.indexOf('[') === 0 || url.indexOf('PLACEHOLDER') !== -1;
    }
  };

  global.MJ_RELEASE_CONFIG = config;
})(typeof window !== 'undefined' ? window : globalThis);
