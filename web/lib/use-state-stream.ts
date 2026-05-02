"use client";
import { useEffect, useState } from "react";
import { State, EMPTY_STATE } from "./state";

export function useStateStream(): State {
  const [state, setState] = useState<State>(EMPTY_STATE);
  useEffect(() => {
    const es = new EventSource("/api/state");
    es.onmessage = (e) => {
      try {
        setState(JSON.parse(e.data));
      } catch {
        /* keep prior state */
      }
    };
    return () => es.close();
  }, []);
  return state;
}
