import { randomBytes } from 'node:crypto';
import { writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import pg from 'pg';
import { database } from './db-config.mjs';

const adminUser = process.env.POSTGRES_USER || 'postgres';

try {
  let user = process.env.NFL_QUERY_USER;
  let password = process.env.NFL_QUERY_PASSWORD;
  if (!user && !password) {
    user = `nfl_ui_${randomBytes(8).toString('hex')}`;
    password = randomBytes(32).toString('hex');
    await writeFile('.env.query', `NFL_QUERY_USER=${user}\nNFL_QUERY_PASSWORD=${password}\n`, {
      flag: 'wx',
      mode: 0o600,
    });
  }
  if (!/^nfl_ui_[a-f0-9]{16}$/.test(user ?? '') || !/^[a-f0-9]{64}$/.test(password ?? '')) {
    throw new Error('Invalid generated reader credentials in .env.query.');
  }

  const role = pg.escapeIdentifier(user);
  const setup = `
    BEGIN;
    DO $setup$
    BEGIN
      IF to_regclass('nfl.games') IS NULL THEN
        RAISE EXCEPTION 'Load the NFL schema and data before setting up the query UI. See README.md.';
      END IF;
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = ${pg.escapeLiteral(user)}) THEN
        CREATE ROLE ${role} LOGIN PASSWORD ${pg.escapeLiteral(password)};
      END IF;
    END
    $setup$;
    GRANT CONNECT ON DATABASE ${pg.escapeIdentifier(database.database)} TO ${role};
    GRANT USAGE ON SCHEMA nfl TO ${role};
    GRANT SELECT ON ALL TABLES IN SCHEMA nfl TO ${role};
    COMMIT;
  `;

  if (process.argv.includes('--docker')) {
    const run = spawnSync('docker', ['compose', 'exec', '-T', 'postgres', 'psql', '-X', '-q',
      '-v', 'ON_ERROR_STOP=1', '-U', adminUser, '-d', database.database], { input: setup, encoding: 'utf8' });
    if (run.error) throw run.error;
    if (run.status !== 0) throw new Error(run.stderr.trim() || `Docker exited with status ${run.status}.`);
  } else {
    const administrator = new pg.Client({ ...database, user: adminUser, password: process.env.POSTGRES_PASSWORD });
    try {
      await administrator.connect();
      await administrator.query(setup);
    } finally {
      await administrator.end();
    }
  }

  const reader = new pg.Client({ ...database, user, password });
  try {
    await reader.connect();
    await reader.query('SELECT 1 FROM nfl.games LIMIT 1');
  } finally {
    await reader.end();
  }
  console.log('NFL query login is ready. Run npm start.');
} catch (error) {
  console.error(`Database setup failed: ${error.message}`);
  process.exitCode = 1;
}
