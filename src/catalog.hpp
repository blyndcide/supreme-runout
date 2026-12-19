#ifndef _FILE_OFFSET_BITS
#define _FILE_OFFSET_BITS 64
#endif
#include <dirent.h>
#include <algorithm>
#include <map>
#include "json.hpp"
#include <fstream>
#include <iostream>

#include <sys/stat.h>
#include <unistd.h>
using namespace std;
struct Game {string title,core,res,rom,art;};
vector<Game> games;
string statusText;
bool safe(const string& s){return !s.empty() && s.size()<512 && s.find_first_of("\r\n\t|\\")==string::npos && s.find('\0')==string::npos;}
string folded(string s){
 for(char& c:s)if(c>='A'&&c<='Z')c+='a'-'A';
 return s;
}
vector<string> children(const string& dir,bool directories){
 vector<string> names;
 DIR* handle=opendir(dir.c_str());if(!handle)return names;
 while(auto entry=readdir(handle)){
  string name=entry->d_name;struct stat st;
  if(name[0]=='.'||!safe(name)||lstat((dir+"/"+name).c_str(),&st))continue;
  if(directories?S_ISDIR(st.st_mode):S_ISREG(st.st_mode))names.push_back(name);
 }
 closedir(handle);sort(names.begin(),names.end());return names;
}
struct Platform {string folder,core;vector<string> formats;};
const Platform platforms[]={
 {"dreamcast","flycast-lite",{"m3u","gdi","cue","chd","cdi","zip"}},
 {"ps1","pcsx_rearmed",{"m3u","cue","ccd","toc","chd","pbp","iso","img","mdf","cbn","bin"}},
 {"psp","ppsspp",{"iso","cso","pbp","chd"}},
 {"n64","mupen64plus_next",{"z64","n64","v64","ndd","bin"}},
 {"fbneo","fbneo",{"zip","7z"}}, {"mame2003","mame2003",{"zip"}}
};
bool supportedRom(const Platform& p,const string& name){
 auto dot=name.rfind('.');
 return dot!=string::npos && dot!=0 &&
        find(p.formats.begin(),p.formats.end(),name.substr(dot+1))!=p.formats.end();
}
string gameFile(const Platform& p,const string& title,const map<string,string>& files,
                const map<string,string>& overrides){
 auto requested=overrides.find(folded(title));
 if(requested!=overrides.end()){
  // Look up only files we found in this directory; never open a path from JSON.
  auto file=files.find(requested->second);
  if(file!=files.end() && supportedRom(p,file->first))return file->second;
  // A folder with only artwork is normal on a freshly flashed card.
  if(statusText.empty() && any_of(files.begin(),files.end(),[&](const auto& f){return supportedRom(p,f.first);}))
   statusText="Check ROM filename: "+title;
  return "";
 }
 for(const auto& ext:p.formats){
  string suffix="."+ext;auto match=files.find(folded(title)+suffix);
  if(match!=files.end())return match->second;
  string chosen;
  for(auto& it:files){const auto& name=it.first;
   if(name.size()<=suffix.size()||name.compare(name.size()-suffix.size(),suffix.size(),suffix))continue;
   if(!chosen.empty()){
    if(statusText.empty())statusText="Multiple ROMs: set rom in games.json for "+title;
    return "";
   }
   chosen=it.second;
  }
  if(!chosen.empty())return chosen;
 }
 return "";
}
void catalog(string root){
 games.clear();statusText.clear();map<string,size_t> order;map<string,string> overrides;
 try{
  ifstream f(root+"/games.json");
  if(f){
   // Preserve the author's order rather than sorting JSON keys.
   const auto doc=nlohmann::ordered_json::parse(f);
   if(!doc.is_object())throw runtime_error("Expected a folder map");
   for(auto it=doc.begin();it!=doc.end();++it){
    const auto& item=it.value();
    if(!item.is_object()){statusText="Check games.json  /  Invalid entry skipped";continue;}
    string key=folded(it.key());
    order.emplace(key,order.size());
    if(item.contains("rom"))overrides.emplace(key,item.at("rom").is_string()?folded(item.at("rom").get<string>()):"");
   }
  }
 }catch(const exception&){order.clear();overrides.clear();statusText="Check games.json  /  Showing games alphabetically";}
 for(auto& system:children(root,true))for(const auto& p:platforms){
  if(folded(system)!=p.folder)continue;
  for(auto& title:children(root+"/"+system,true)){
   string dir=system+"/"+title+"/",path=root+"/"+dir;
   map<string,string> files;
   for(auto& name:children(path,false))files.emplace(folded(name),name);
   string rom=gameFile(p,title,files,overrides);
   if(rom.empty())continue;
   Game g{title,p.core,"native",dir+rom,""};
   for(auto cover:{"cover.jpg","cover.jpeg","cover.png"})if(files.count(cover)){g.art=path+files.at(cover);break;}
   games.push_back(g);
  }
 }
 auto rank=[&](const Game& g){string name=folded(g.title);auto i=order.find(name);
  return make_tuple(i==order.end()?order.size():i->second,name,g.rom);};
 sort(games.begin(),games.end(),[&](const Game& a,const Game& b){return rank(a)<rank(b);});
 if(games.empty()&&statusText.empty())statusText="No games found  /  Add your games to the GAMES drive";
 games.push_back({"RetroArch","retroarch","native","",""});games.push_back({"Return to OutRun Supreme","stock","native","",""});
}
int listing(){for(auto& g:games)cout<<g.title<<'|'<<g.core<<'|'<<g.res<<'|'<<g.rom<<'|'<<g.art<<'\n';return 0;}
#ifdef LIST_ONLY
int main(int argc,char** argv){
 catalog(argv[2]);
 if(string(argv[1])=="--status"){cout<<statusText<<endl;return 0;}
 return listing();
}
#endif
