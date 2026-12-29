#pragma once
#include <string>

namespace N3ds {
struct Title { const char* code; const char* id; const char* name; };
inline const Title kTitles[] = {
    { "EKJA", "0004000000055D00", "POKEMON X" },
    { "EK2A", "0004000000055E00", "POKEMON Y" },
    { "ECRA", "000400000011C400", "POKEMON OMEGA RUBY" },
    { "ECLA", "000400000011C500", "POKEMON ALPHA SAPPHIRE" },
    { "A2AA", "00040000001B5000", "POKEMON ULTRA SUN" },
    { "A2BA", "00040000001B5100", "POKEMON ULTRA MOON" },
};
inline const Title* ById(const std::string& id)
{
    for (const Title& t : kTitles)
        if (id == t.id) return &t;
    return nullptr;
}
}
