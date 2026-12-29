#include <cassert>
#include <fstream>
#include <string>
#include <unistd.h>
#include "../frontend/n3ds.h"
#include "../frontend/ios_3ds_probe.h"
int main() {
    char path[] = "/tmp/fulldex-XXXXXX";
    int fd = mkstemp(path);
    if (fd < 0) return 1;
    close(fd);
    assert(N3ds::IosProbe(path) == "invalid-header");
    char buf[512]{};
    auto writeHeader = [&]{ std::ofstream(path, std::ios::binary).write(buf, sizeof buf); };
    writeHeader();
    assert(N3ds::IosProbe(path) == "invalid-header");
    memcpy(buf + 256, "NCSD", 4);
    writeHeader();
    assert(N3ds::IosProbe(path) == "unknown-title");
    for (const auto& title : N3ds::kTitles) {
        auto id = std::stoull(title.id, nullptr, 16);
        for (int i=0; i<8; ++i) buf[264+i] = char(id >> (8*i));
        writeHeader();
        assert(N3ds::IosProbe(path) == std::string(title.code)+" "+title.id+" runtime=missing");
    }
    unlink(path);
    assert(N3ds::IosProbe(path) == "unavailable");
}
