#!/usr/bin/env node

// Blackbox CLI v2 Wrapper
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { existsSync } from 'fs';

// Determine installation directory
const installDir = process.env.BLACKBOX_INSTALL_DIR || join(process.env.HOME, '.blackbox-cli-v2');
const cliEntry = join(installDir, 'packages', 'cli', 'dist', 'index.js');

// Verify CLI entry point exists
if (!existsSync(cliEntry)) {
  console.error('Error: Blackbox CLI v2 installation not found at:', installDir);
  console.error('Expected entry point:', cliEntry);
  console.error('\nPlease reinstall Blackbox CLI v2.');
  process.exit(1);
}

// Set up environment
process.env.BLACKBOX_CLI_V2_ROOT = installDir;

// Load and execute the CLI using dynamic import
try {
  await import(cliEntry);
} catch (error) {
  console.error('Error running Blackbox CLI v2:', error.message);
  process.exit(1);
}
