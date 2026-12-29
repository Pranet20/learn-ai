"use client";
import { useEffect } from "react";
import Sidebar from './Sidebar';
import AIChatbot from './AIChatbot'; 

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    const reset = (event: StorageEvent) => {
      if (event.key === "token" || event.key === null) window.location.reload();
    };
    window.addEventListener("storage", reset);
    return () => window.removeEventListener("storage", reset);
  }, []);
  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      <Sidebar />
      
      <main className="flex-1 overflow-y-auto relative">
        {children}
        <AIChatbot /> 
      </main>
    </div>
  );
}