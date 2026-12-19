const mods = import.meta.glob("../features/*/routes.jsx", { eager: true });

export const routes = Object.values(mods).flatMap((m) => m.routes ?? []);
export const nav = Object.values(mods).flatMap((m) => m.nav ?? []);
