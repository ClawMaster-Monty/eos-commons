export default {
  async fetch(request) {
    if (request.method === 'OPTIONS') {
      return new Response(null, {
        headers: {
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Allow-Methods': 'POST',
          'Access-Control-Allow-Headers': 'Content-Type',
        },
      });
    }

    if (request.method !== 'POST') {
      return new Response('POST only', { status: 405 });
    }

    const { email } = await request.json();

    const res = await fetch(
      'https://api.agentmail.to/v0/lists/send/allow',
      {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${AGENTMAIL_API_KEY}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ entry: email, entry_type: 'email' }),
      }
    );

    return new Response(null, {
      status: res.ok ? 200 : 500,
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  },
};
