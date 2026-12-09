import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import pg from 'pg';
import { database } from './db-config.mjs';

const { NFL_QUERY_USER: user, NFL_QUERY_PASSWORD: password } = process.env;
if (!user || !password) {
  console.error('Run npm run db:setup to create the NFL query login.');
  process.exit(1);
}

const pool = new pg.Pool({ ...database, user, password, max: 4 });
pool.on('error', (error) => console.error('Idle database connection:', error.message));

const rowLimit = 1000;
const staticFiles = new Map([
  ['/', ['index.html', 'text/html']],
  ['/styles.css', ['styles.css', 'text/css']],
  ['/app.js', ['app.js', 'text/javascript']],
]);

const schemaQuery = `
  SELECT table_name, column_name, data_type
  FROM information_schema.columns
  WHERE table_schema = 'nfl'
  ORDER BY table_name, ordinal_position
`;

class RequestError extends Error {}

async function runQuery(sql) {
  const client = await pool.connect();
  let releaseError;
  try {
    await client.query('BEGIN READ ONLY');
    await client.query("SET LOCAL statement_timeout = '5s'");
    await client.query('SET LOCAL search_path TO nfl');
    const started = performance.now();
    // PostgreSQL parses the query as a cursor body. Extended mode permits one
    // statement even when the editor contains semicolons.
    await client.query({
      text: `DECLARE ui_results NO SCROLL CURSOR FOR\n${sql}`,
      queryMode: 'extended',
    });
    const { rows, fields } = await client.query({
      text: `FETCH FORWARD ${rowLimit + 1} FROM ui_results`,
      rowMode: 'array',
      // Keep PostgreSQL's text representations, including numeric and bigint.
      types: { getTypeParser: () => (value) => value },
    });
    return {
      rows: rows.slice(0, rowLimit),
      columns: fields.map(({ name, dataTypeID }) => ({ name, dataTypeID })),
      truncated: rows.length > rowLimit,
      elapsedMs: Math.round(performance.now() - started),
    };
  } finally {
    try {
      // Discard session settings, locks, and LISTEN registrations between requests.
      await client.query('ROLLBACK');
      await client.query('DISCARD ALL');
    } catch (error) {
      releaseError = error;
    } finally {
      client.release(releaseError);
    }
  }
}

function json(response, status, value) {
  response.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  response.end(JSON.stringify(value));
}

const server = createServer(async (request, response) => {
  response.setHeader('X-Content-Type-Options', 'nosniff');
  response.setHeader('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'");
  try {
    const staticFile = staticFiles.get(request.url);
    if (request.method === 'GET' && staticFile) {
      const [file, type] = staticFile;
      const content = await readFile(new URL(`./public/${file}`, import.meta.url));
      response.writeHead(200, { 'Content-Type': `${type}; charset=utf-8` });
      response.end(content);
    } else if (request.method === 'GET' && request.url === '/api/schema') {
      const { rows } = await pool.query(schemaQuery);
      json(response, 200, rows);
    } else if (request.method === 'POST' && request.url === '/api/query') {
      if (request.headers['content-type']?.split(';')[0] !== 'application/json') {
        return json(response, 415, { error: 'Send the query as JSON.' });
      }
      const chunks = [];
      let size = 0;
      for await (const chunk of request) {
        size += chunk.length;
        if (size > 128 * 1024) {
          json(response, 413, { error: 'The SQL request exceeds 128 KB.' });
          return;
        }
        chunks.push(chunk);
      }
      let body;
      try {
        body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
      } catch {
        throw new RequestError('Send a valid JSON request.');
      }
      if (typeof body?.sql !== 'string' || !body.sql.trim()) {
        throw new RequestError('Enter a SQL query to run.');
      }
      json(response, 200, await runQuery(body.sql));
    } else {
      json(response, 404, { error: 'Page not found.' });
    }
  } catch (error) {
    if (error instanceof RequestError || (request.url === '/api/query' && error.severity)) {
      json(response, 400, { error: error.message });
    } else {
      console.error(error.message);
      json(response, 503, { error: 'Could not reach the NFL database. Check the connection and run npm run db:setup.' });
    }
  }
});

const host = process.env.UI_HOST || '127.0.0.1';
const port = Number(process.env.UI_PORT || 3000);
server.listen(port, host, () => {
  const { address, family, port: listeningPort } = server.address();
  const localHost = address === '0.0.0.0' ? '127.0.0.1' : family === 'IPv6' ? `[${address}]` : address;
  console.log(`NFL Query Studio is running at http://${localHost}:${listeningPort}`);
  if (address === '0.0.0.0') {
    console.log(`On another device, open http://<this computer's LAN IP>:${listeningPort}`);
  }
});
