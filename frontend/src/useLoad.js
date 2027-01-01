import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

export function useLoad(path) {
  const [state, setState] = useState({ data: null, error: "" });
  const load = useCallback(() => {
    setState({ data: null, error: "" });
    api(path).then((data) => setState({ data, error: "" })).catch((e) => setState({ data: null, error: e.message }));
  }, [path]);
  useEffect(load, [load]);
  return { ...state, load, set: (data) => setState({ data, error: "" }) };
}
