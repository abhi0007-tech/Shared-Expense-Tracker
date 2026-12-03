export async function request(path, token, method = 'GET', data) {
  let response;
  try {
    response = await fetch('/api' + path, {
      method,
      cache: 'no-store',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: 'Bearer ' + token } : {}),
      },
      ...(data ? { body: JSON.stringify(data) } : {}),
    });
  } catch {
    throw Error('Cannot reach Shared Space. Check your connection and try again.');
  }
  const result = await response.json();
  if (!response.ok)
    throw Error(typeof result.detail === 'string' ? result.detail : 'Check the form and try again');
  return result;
}
