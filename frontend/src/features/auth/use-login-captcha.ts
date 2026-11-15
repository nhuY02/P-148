"use client";

import { useState } from "react";
import { ApiRequestError, type LoginCaptchaChallenge } from "@/services/proposed-api";
import { normalizeLoginEmail } from "./use-login-lockout";

export function useLoginCaptcha(email: string) {
  const [state, setState] = useState<{ email: string; challenge: LoginCaptchaChallenge; token?: string; revision: number }>();
  const active = state?.email === normalizeLoginEmail(email) ? state : undefined;
  return {
    challenge: active?.challenge,
    token: active?.token,
    revision: active?.revision ?? 0,
    blocked: Boolean(active && !active.token),
    setToken(token?: string) { setState(previous => previous ? { ...previous, token } : previous); },
    invalidate() { setState(previous => previous ? { ...previous, token: undefined, revision: previous.revision + 1 } : previous); },
    clear() { setState(undefined); },
    recordChallenge(cause: unknown, attemptedEmail: string) {
      if (!(cause instanceof ApiRequestError) || !cause.captcha) return false;
      setState(previous => ({ email: normalizeLoginEmail(attemptedEmail), challenge: cause.captcha!, revision: (previous?.revision ?? 0) + 1 }));
      return true;
    },
  };
}
