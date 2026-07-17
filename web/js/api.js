export async function fetchState() {
  const res = await fetch('./api/state');
  const data = await res.json();
  if (data.error) {
    throw new Error(data.error);
  }
  return data;
}
