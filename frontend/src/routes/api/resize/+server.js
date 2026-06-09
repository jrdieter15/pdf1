import { env } from '$env/dynamic/private';

const BACKEND_URL = env.BACKEND_URL || 'http://127.0.0.1:8000';

export const POST = async ({ request }) => {
  const contentType = request.headers.get('content-type');
  const body = await request.arrayBuffer();

  const response = await fetch(`${BACKEND_URL}/resize`, {
    method: 'POST',
    headers: {
      'content-type': contentType ?? 'multipart/form-data',
    },
    body,
  });

  const data = await response.arrayBuffer();
  return new Response(data, {
    status: response.status,
    headers: {
      'content-type': response.headers.get('content-type') ?? 'application/pdf',
    },
  });
};
