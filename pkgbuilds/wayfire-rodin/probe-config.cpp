#include <wayfire/config/file.hpp>
#include <wayfire/config/types.hpp>
#include <wayfire/config/option-wrapper.hpp>
#include <wayfire/config/compound-option.hpp>
#include <wayfire/util/log.hpp>
#include <cassert>
#include <iostream>
#include <sstream>
using namespace wf;
using namespace wf::config;
int main(int argc, char**argv) {
    if (argc != 3) return 2;
    std::stringstream log;
    wf::log::initialize_logging(log, wf::log::LOG_LEVEL_DEBUG, wf::log::LOG_COLOR_MODE_OFF);
    auto manager = build_configuration({argv[1]}, "", argv[2]);
    for (auto key : {"core/plugins", "input/xkb_layout", "workarounds/enable_input_method_v2", "scale/toggle_all", "expo/toggle", "grid/slot_c", "animate/duration", "autostart/autostart_wf_shell"}) {
        auto s=std::string(key); auto sep=s.find('/');
        auto sec=manager.get_section(s.substr(0,sep));
        if (!sec) { std::cerr<<"missing section "<<s<<"\n"; return 1;}
        auto opt=sec->get_option(s.substr(sep+1));
        std::cout<<s<<"="<<opt->get_value_str()<<"\n";
    }
    auto bindings=std::dynamic_pointer_cast<wf::config::compound_option_t>(manager.get_section("command")->get_option("bindings"));
    auto commands=bindings->get_value<std::string,wf::activatorbinding_t>();
    assert(commands.size()==2);
    for (const auto& [id, command, binding] : commands) {
        std::cout << "binding." << id << "=" << command << " | " << wf::option_type::to_string(binding) << "\n";
        assert((id=="apps" && command=="/usr/lib/wayfire-rodin/ui apps") ||
               (id=="osk" && command=="/usr/lib/wayfire-rodin/ui osk"));
    }
    assert(manager.get_option<bool>("workarounds/enable_input_method_v2")->get_value());
    assert(manager.get_option<std::string>("input/xkb_layout")->get_value()=="br");
    auto a=wf::option_type::from_string<wf::touchgesture_t>("edge-swipe up 2");
    auto b=wf::option_type::from_string<wf::touchgesture_t>("edge-swipe 2 up");
    assert(a && !b);
    std::cerr<<log.str();
}
