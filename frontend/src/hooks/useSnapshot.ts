import { useEffect, useState } from "react";
import { api } from "../lib/api";

/** Serialized, abortable polling; a failed refresh never erases the last snapshot. */
export function useSnapshot<T>(path: string | null, interval = 0) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const [updated, setUpdated] = useState("");
  useEffect(() => {
    setData(null);
    setLoading(true);
    setError("");
  }, [path]);
  useEffect(() => {
    if (!path) {
      setLoading(false);
      return;
    }
    const c = new AbortController();
    let timer: number | undefined;
    let failures = 0;
    async function load() {
      try {
        const value = await api<T>(path!, undefined, c.signal);
        if (c.signal.aborted) return;
        setData(value);
        setError("");
        failures = 0;
        setUpdated(new Date().toLocaleTimeString());
      } catch (e) {
        if (!c.signal.aborted) {
          setError((e as Error).message);
          failures++;
        }
      } finally {
        if (!c.signal.aborted) {
          setLoading(false);
          if (interval)
            timer = window.setTimeout(
              load,
              Math.min(30000, interval * 2 ** Math.min(failures, 4)),
            );
        }
      }
    }
    void load();
    return () => {
      c.abort();
      window.clearTimeout(timer);
    };
  }, [path, interval, revision]);
  return {
    data,
    error,
    loading,
    updated,
    refresh: () => setRevision((n) => n + 1),
  };
}
