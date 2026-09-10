// Cross-language contract tool.
//
// The C++ half of REQ-CON-002. It encodes a canonical fixture into
// deterministic Protobuf bytes and verifies bytes produced elsewhere against
// the same fixture, field for field, using MessageDifferencer -- not a JSON
// string comparison, which would only prove that two printers agree.
//
//   contract_tool encode   <fixtures_dir> <name> <out.bin>
//   contract_tool verify   <fixtures_dir> <name> <in.bin>
//   contract_tool selftest [fixtures_dir]
//   contract_tool version

#include <google/protobuf/descriptor.h>
#include <google/protobuf/io/coded_stream.h>
#include <google/protobuf/io/zero_copy_stream_impl_lite.h>
#include <google/protobuf/message.h>
#include <google/protobuf/util/json_util.h>
#include <google/protobuf/util/message_differencer.h>

#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "r360/common/v1/common.pb.h"
#include "r360/contract_version.h"
#include "r360/evidence/v1/evidence.pb.h"
#include "r360/reasoning/v1/reasoning.pb.h"
#include "r360/service/v1/services.pb.h"
#include "r360/stream/v1/stream.pb.h"

namespace {

namespace fs = std::filesystem;
using google::protobuf::Message;
using google::protobuf::util::MessageDifferencer;

std::string ReadFile(const fs::path& path) {
  std::ifstream in(path, std::ios::binary);
  if (!in) {
    throw std::runtime_error("cannot read " + path.string());
  }
  std::ostringstream buffer;
  buffer << in.rdbuf();
  return buffer.str();
}

void WriteFile(const fs::path& path, const std::string& bytes) {
  std::ofstream out(path, std::ios::binary);
  if (!out) {
    throw std::runtime_error("cannot write " + path.string());
  }
  out.write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
}

std::string Trim(std::string value) {
  while (!value.empty() && std::isspace(static_cast<unsigned char>(value.back())) != 0) {
    value.pop_back();
  }
  return value;
}

// Instantiate any contract message by its fully qualified name. The generated
// pool is populated by linking every generated translation unit into this
// binary, so a message that is not linked in is a build error rather than a
// silent test gap.
std::unique_ptr<Message> MakeMessage(const std::string& type_name) {
  const google::protobuf::Descriptor* descriptor =
      google::protobuf::DescriptorPool::generated_pool()->FindMessageTypeByName(type_name);
  if (descriptor == nullptr) {
    throw std::runtime_error("unknown message type " + type_name);
  }
  const Message* prototype =
      google::protobuf::MessageFactory::generated_factory()->GetPrototype(descriptor);
  return std::unique_ptr<Message>(prototype->New());
}

struct Fixture {
  std::string name;
  std::string type_name;
  std::unique_ptr<Message> message;
};

Fixture LoadFixture(const fs::path& dir, const std::string& name) {
  Fixture fixture;
  fixture.name = name;
  fixture.type_name = Trim(ReadFile(dir / (name + ".type")));
  fixture.message = MakeMessage(fixture.type_name);
  const std::string json = ReadFile(dir / (name + ".json"));
  const auto status = google::protobuf::util::JsonStringToMessage(json, fixture.message.get());
  if (!status.ok()) {
    throw std::runtime_error("fixture " + name + " is not valid " + fixture.type_name + ": " +
                             status.ToString());
  }
  return fixture;
}

// Deterministic serialization: map entries ordered by key, so the same logical
// message is the same bytes in both languages and across runs (REQ-CON-010).
std::string SerializeDeterministic(const Message& message) {
  std::string out;
  {
    google::protobuf::io::StringOutputStream stream(&out);
    google::protobuf::io::CodedOutputStream coded(&stream);
    coded.SetSerializationDeterministic(true);
    if (!message.SerializeToCodedStream(&coded)) {
      throw std::runtime_error("serialization failed");
    }
  }
  return out;
}

std::vector<std::string> FixtureNames(const fs::path& dir) {
  std::vector<std::string> names;
  for (const auto& entry : fs::directory_iterator(dir)) {
    if (entry.path().extension() == ".type") {
      names.push_back(entry.path().stem().string());
    }
  }
  std::sort(names.begin(), names.end());
  return names;
}

int Encode(const fs::path& dir, const std::string& name, const fs::path& out) {
  const Fixture fixture = LoadFixture(dir, name);
  WriteFile(out, SerializeDeterministic(*fixture.message));
  return 0;
}

int Verify(const fs::path& dir, const std::string& name, const fs::path& in) {
  const Fixture fixture = LoadFixture(dir, name);
  const std::unique_ptr<Message> decoded = MakeMessage(fixture.type_name);
  const std::string bytes = ReadFile(in);
  if (!decoded->ParseFromString(bytes)) {
    std::cerr << "verify: " << name << ": bytes are not a valid " << fixture.type_name << std::endl;
    return 1;
  }
  std::string report;
  MessageDifferencer differencer;
  differencer.ReportDifferencesToString(&report);
  if (!differencer.Compare(*fixture.message, *decoded)) {
    std::cerr << "verify: " << name << ": decoded message differs from fixture" << std::endl
              << report;
    return 1;
  }
  std::cout << "verify: " << name << " matches " << fixture.type_name << " field for field"
            << std::endl;
  return 0;
}

int SelfTest(const fs::path& dir) {
  const std::vector<std::string> names = FixtureNames(dir);
  if (names.empty()) {
    std::cerr << "selftest: no fixtures under " << dir << std::endl;
    return 1;
  }
  for (const std::string& name : names) {
    const Fixture fixture = LoadFixture(dir, name);
    const std::string first = SerializeDeterministic(*fixture.message);
    const std::string second = SerializeDeterministic(*fixture.message);
    if (first != second) {
      std::cerr << "selftest: " << name << ": serialization is not deterministic" << std::endl;
      return 1;
    }
    const std::unique_ptr<Message> decoded = MakeMessage(fixture.type_name);
    if (!decoded->ParseFromString(first)) {
      std::cerr << "selftest: " << name << ": round trip failed to parse" << std::endl;
      return 1;
    }
    if (!MessageDifferencer::Equals(*fixture.message, *decoded)) {
      std::cerr << "selftest: " << name << ": round trip changed the message" << std::endl;
      return 1;
    }
    std::cout << "selftest: " << name << " (" << fixture.type_name << ") ok, " << first.size()
              << " bytes" << std::endl;
  }
  std::cout << "selftest: " << names.size() << " fixtures, contract " << r360::kContractVersion
            << std::endl;
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    const std::vector<std::string> args(argv + 1, argv + argc);
    if (args.empty()) {
      std::cerr << "usage: contract_tool <encode|verify|selftest|version> ..." << std::endl;
      return 2;
    }
    if (args[0] == "version") {
      std::cout << r360::kContractVersion << std::endl;
      return 0;
    }
    if (args[0] == "selftest") {
      return SelfTest(args.size() > 1 ? fs::path(args[1]) : fs::path("tests/fixtures/canonical"));
    }
    if (args[0] == "encode" && args.size() == 4) {
      return Encode(args[1], args[2], args[3]);
    }
    if (args[0] == "verify" && args.size() == 4) {
      return Verify(args[1], args[2], args[3]);
    }
    std::cerr << "usage: contract_tool <encode|verify|selftest|version> ..." << std::endl;
    return 2;
  } catch (const std::exception& error) {
    std::cerr << "contract_tool: " << error.what() << std::endl;
    return 1;
  }
}
