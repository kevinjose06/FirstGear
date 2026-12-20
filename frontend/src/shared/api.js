import axios from "axios";
import { showToast } from "./toast";

export const api = axios.create({ baseURL: "/api" });

function toFriendlyMessage(error) {
  if (!error?.response) {
    return "Unable to reach the server. Please check your connection and try again.";
  }
  const status = error.response.status;
  const raw = error.response.data?.detail;

  if (status >= 500) {
    return "Something went wrong on our side. Please try again in a moment.";
  }
  if (status === 401) {
    return typeof raw === "string" && raw === "Invalid OTP"
      ? "The OTP you entered is incorrect. Please try again."
      : "Your session has expired. Please sign in again.";
  }
  if (status === 403) {
    return "You don't have permission to perform this action.";
  }
  if (status === 422) {
    return "Please check the entered details and try again.";
  }
  if (typeof raw === "string") {
    const technical = /traceback|exception|sqlite|sqlalchemy|error:|syntax|null|undefined|stack/i;
    if (!technical.test(raw) && raw.length <= 160) {
      return raw;
    }
  }
  if (status === 404) {
    return "The requested record could not be found.";
  }
  if (status === 409) {
    return "This slot or record conflicts with an existing booking. Please choose another option.";
  }
  return "Could not complete your request. Please try again.";
}

api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem("token");
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    const friendly = toFriendlyMessage(error);
    // Avoid noisy popup on background /accounts/me check when logged out
    const url = error?.config?.url || "";
    if (!url.includes("/accounts/me")) {
      showToast(friendly, "error");
    }
    if (error?.response?.data) {
      error.response.data.detail = friendly;
    }
    return Promise.reject(error);
  }
);
