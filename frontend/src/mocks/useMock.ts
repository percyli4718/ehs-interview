export function useMock<T>(mockData: T): { data: T; loading: boolean; error: null } {
  return { data: mockData, loading: false, error: null };
}
