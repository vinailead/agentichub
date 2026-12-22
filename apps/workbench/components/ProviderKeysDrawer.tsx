"use client";

import { useState } from "react";
import { loadSessionKeys, saveSessionKeys } from "@/lib/engine-client";
import { PROVIDER_OPTIONS, type SessionKeys } from "@/lib/studio-types";

export function ProviderKeysDrawer({
  open,
  onClose,
  onSaved,
}: {
  open: boolean;
  onClose: () => void;
  onSaved: (keys: SessionKeys) => void;
}) {
  const [keys, setKeys] = useState<SessionKeys>(() => loadSessionKeys());

  if (!open) return null;

  function handleSave(e: React.FormEvent) {
    e.preventDefault();
    saveSessionKeys(keys);
    onSaved(keys);
    onClose();
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/75">
      <div className="flex h-full w-full max-w-md flex-col justify-between overflow-y-auto border-l border-[#222] bg-[#0A0A0A] p-6">
        <div>
          <div className="flex items-center justify-between border-b border-[#222] pb-4">
            <div>
              <h2 className="text-sm font-semibold text-white">Environment &amp; Provider Keys</h2>
              <p className="mt-0.5 text-xs text-[#888]">
                Stored in sessionStorage only. Forwarded per request, never logged.
              </p>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-[#222] px-2.5 py-1 text-xs text-[#888] hover:border-[#444] hover:text-white"
            >
              Close
            </button>
          </div>

          <form id="keys-form" onSubmit={handleSave} className="mt-5 flex flex-col gap-4">
            <div className="border-b border-[#1F1F1F] pb-4">
              <label className="mb-1.5 block text-xs font-medium text-[#EDEDED]">
                Tavily Live Search API Key
              </label>
              <input
                type="password"
                placeholder="tvly-..."
                value={keys.tavilyApiKey}
                onChange={(e) => setKeys({ ...keys, tavilyApiKey: e.target.value })}
                className="w-full rounded-md border border-[#222] bg-black px-3 py-2 font-mono text-xs text-white placeholder-[#555] focus:border-white focus:outline-none"
              />
              <p className="mt-1 text-[11px] text-[#777]">
                Optional. Leave blank to use zero-key open live web search.
              </p>
            </div>

            {PROVIDER_OPTIONS.filter((p) => p.requiresKey).map((provider) => (
              <div key={provider.id}>
                <label className="mb-1.5 flex items-center justify-between text-xs font-medium text-[#EDEDED]">
                  <span>{provider.label}</span>
                  <span className="font-mono text-[10px] text-[#666]">{provider.tier}</span>
                </label>
                <input
                  type="password"
                  placeholder={provider.placeholder}
                  value={keys.providerKeys[provider.id] ?? ""}
                  onChange={(e) =>
                    setKeys({
                      ...keys,
                      providerKeys: { ...keys.providerKeys, [provider.id]: e.target.value },
                    })
                  }
                  className="w-full rounded-md border border-[#222] bg-black px-3 py-2 font-mono text-xs text-white placeholder-[#555] focus:border-white focus:outline-none"
                />
              </div>
            ))}
          </form>
        </div>

        <div className="mt-6 flex items-center justify-end gap-2 border-t border-[#222] pt-4">
          <button
            type="button"
            onClick={onClose}
            className="rounded-md border border-[#222] px-3.5 py-1.5 text-xs font-medium text-[#888] hover:border-[#444] hover:text-white"
          >
            Cancel
          </button>
          <button
            type="submit"
            form="keys-form"
            className="rounded-md bg-white px-4 py-1.5 text-xs font-medium text-black hover:bg-[#E5E5E5]"
          >
            Save Keys
          </button>
        </div>
      </div>
    </div>
  );
}
