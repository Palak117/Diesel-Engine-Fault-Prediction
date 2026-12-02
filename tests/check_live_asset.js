const https = require('https');

https.get('https://autoguard-ai-frontend-h74t.onrender.com/', (res) => {
  let data = '';
  res.on('data', chunk => data += chunk);
  res.on('end', () => {
    const match = data.match(/src="(\/assets\/index-[^"]+\.js)"/);
    console.log('Status:', res.statusCode);
    console.log('Script tag match:', match ? match[1] : 'No match found');
    console.log('HTML snippet:', data.slice(0, 500));
  });
}).on('error', err => console.error('Fetch error:', err.message));
