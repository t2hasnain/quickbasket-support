"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  ApiClientError,
  type CartState,
  type UserPublic,
  getStoredToken,
  qbApi,
  setStoredToken,
} from "@/lib/api";

interface AuthContextValue {
  user: UserPublic | null;
  loading: boolean;
  cart: CartState;
  cartOpen: boolean;
  setCartOpen: (open: boolean) => void;
  loginWithToken: (token: string, user: UserPublic) => Promise<void>;
  logout: () => void;
  refreshCart: () => Promise<void>;
  addToCart: (sku: string, qty?: number) => Promise<void>;
  updateCartQty: (sku: string, qty: number) => Promise<void>;
}

const EMPTY_CART: CartState = {
  items: [],
  subtotal: 0,
  delivery_fee: 0,
  free_delivery_threshold: 5000,
  amount_to_free_delivery: 5000,
  total: 0,
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [loading, setLoading] = useState(true);
  const [cart, setCart] = useState<CartState>(EMPTY_CART);
  const [cartOpen, setCartOpen] = useState(false);

  const refreshCart = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setCart(EMPTY_CART);
      return;
    }
    try {
      const nextCart = await qbApi<CartState>("/cart");
      setCart(nextCart);
    } catch {
      setCart(EMPTY_CART);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function hydrate() {
      const token = getStoredToken();
      if (!token) {
        if (active) setLoading(false);
        return;
      }
      try {
        const me = await qbApi<UserPublic>("/auth/me");
        if (!active) return;
        setUser(me);
        const c = await qbApi<CartState>("/cart");
        if (active) setCart(c);
      } catch (err) {
        // Only log out on real 401/403 auth rejection — never on transient 502/network hiccups
        if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
          setStoredToken(null);
          if (active) {
            setUser(null);
            setCart(EMPTY_CART);
          }
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void hydrate();
    return () => {
      active = false;
    };
  }, []);

  const loginWithToken = useCallback(async (token: string, nextUser: UserPublic) => {
    setStoredToken(token);
    setUser(nextUser);
    try {
      const c = await qbApi<CartState>("/cart");
      setCart(c);
    } catch {
      setCart(EMPTY_CART);
    }
  }, []);

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setCart(EMPTY_CART);
    setCartOpen(false);
  }, []);

  const addToCart = useCallback(async (sku: string, qty = 1) => {
    const updated = await qbApi<CartState>("/cart/items", {
      method: "POST",
      body: JSON.stringify({ sku, qty }),
    });
    setCart(updated);
  }, []);

  const updateCartQty = useCallback(async (sku: string, qty: number) => {
    const updated = await qbApi<CartState>(`/cart/items/${encodeURIComponent(sku)}`, {
      method: "PATCH",
      body: JSON.stringify({ qty }),
    });
    setCart(updated);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        cart,
        cartOpen,
        setCartOpen,
        loginWithToken,
        logout,
        refreshCart,
        addToCart,
        updateCartQty,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
