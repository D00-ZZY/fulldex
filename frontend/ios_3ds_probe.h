// Metadata only. No save sync or launch until an iOS runtime is linked.
#pragma once
#include "n3ds_titles.h"
#include <cstdio>
#include <cstring>
#include <string>
#include <sys/stat.h>

namespace N3ds {
inline std::string IosProbe(const std::string& path)
{
    struct stat st{};
    if (lstat(path.c_str(), &st) || !S_ISREG(st.st_mode)) return "unavailable";
    FILE* f = std::fopen(path.c_str(), "rb");
    if (!f) return "unreadable";
    unsigned char header[512];
    const auto n = std::fread(header, 1, sizeof header, f);
    std::fclose(f);
    if (n != sizeof header || std::memcmp(header + 256, "NCSD", 4)) return "invalid-header";
    char id[17]{};
    for (int i = 0; i < 8; ++i)
        std::snprintf(id + 2*i, 3, "%02X", unsigned(header[0x10f-i]));
    const auto* title = ById(id);
    if (!title) return "unknown-title";
    return std::string(title->code) + " " + id + " runtime=missing";
}
}
