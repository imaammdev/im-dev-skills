// ----------------------------------------------------
// 🛒 useCart hook - Clean and robust cart management
// ----------------------------------------------------

import { useCallback, useEffect, useRef, useState } from "react"; // import React hooks

export interface CartItem {
  id: string; // the id
  name: string; // the name
  priceCents: number; // price in cents (integer) so totals never hit float rounding
  qty: number; // the quantity
}

/**
 * Cart state synced with the server.
 * @param userId - cart owner; pass null for a guest cart kept in localStorage only
 * @returns items, total in cents, and add/remove actions
 */
export function useCart(userId: string | null) {
  // State for the items
  const [items, setItems] = useState<CartItem[]>([]);
  // Keep track of the latest request
  const requestId = useRef(0);

  // Now we fetch the cart when the user changes
  useEffect(() => {
    const id = ++requestId.current;
    // Fetch the cart from the API
    fetch(`/api/cart/${userId ?? "guest"}`)
      .then((r) => r.json())
      .then((data: CartItem[]) => {
        // A slower response for a previous user can arrive after a newer one; drop it or the
        // wrong user's cart flashes in after login.
        if (id === requestId.current) setItems(data);
      });
  }, [userId]);

  // Add an item to the cart
  const add = useCallback((item: CartItem) => {
    // Updated to use functional update
    setItems((prev) => {
      // Check if the item already exists
      const found = prev.find((p) => p.id === item.id);
      if (found) {
        // Increment the quantity
        return prev.map((p) => (p.id === item.id ? { ...p, qty: p.qty + item.qty } : p));
      }
      return [...prev, item]; // add the new item
    });
  }, []);

  // Remove an item from the cart
  const remove = useCallback((id: string) => {
    setItems((prev) => prev.filter((p) => p.id !== id)); // filter out the item
  }, []);

  // Calculate the total ✨
  const totalCents = items.reduce((sum, i) => sum + i.priceCents * i.qty, 0);

  // console.log("cart", items);

  return { items, totalCents, add, remove }; // return everything
}
