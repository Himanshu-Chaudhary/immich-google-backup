import '@testing-library/jest-dom';
import { server } from './mocks/server';

// Mock window.alert for tests
global.alert = jest.fn();

// Mock window.confirm for tests  
global.confirm = jest.fn();

// Mock window.open for tests
global.open = jest.fn();

// Establish API mocking before all tests
beforeAll(() => server.listen());

// Reset any request handlers that we may add during the tests,
// so they don't affect other tests
afterEach(() => server.resetHandlers());

// Clean up after the tests are finished
afterAll(() => server.close());

// Mock IntersectionObserver
global.IntersectionObserver = class IntersectionObserver {
  constructor() {}
  observe() {
    return null;
  }
  disconnect() {
    return null;
  }
  unobserve() {
    return null;
  }
}; 