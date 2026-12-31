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
struct Platform {string folder,core,label,system;vector<string> formats;};
// Sidebar order follows the displayed core names. Keep games contiguous so
// attract mode can still sample the entire flat catalog with equal odds.
const Platform platforms[]={
 {"fbneo","fbneo","FinalBurn Neo","Arcade",{"zip","7z"}},
 {"dreamcast","flycast-lite","Flycast Lite","DC / NAOMI / AW",{"m3u","gdi","cue","chd","cdi","zip"}},
 {"mame2003","mame2003","MAME 2003","Arcade",{"zip"}},
 {"n64","mupen64plus_next","Mupen64Plus-Next","Nintendo 64",{"z64","n64","v64","ndd","bin"}},
 {"ps1","pcsx_rearmed","PCSX-ReARMed","PlayStation",{"m3u","cue","ccd","toc","chd","pbp","iso","img","mdf","cbn","bin"}},
 {"psp","ppsspp","PPSSPP","PSP",{"iso","cso","pbp","chd"}}
};
struct Group {
 string folder,label,system;
 int first,count,offset=0;
 int index(int delta=0) const {return first+(offset+delta+count)%count;}
};
vector<Group> groups;
int current=0;
void selectGame(int index){
 for(int i=0;i<int(groups.size());++i){
  auto& g=groups[i];
  if(index>=g.first && index<g.first+g.count){
   current=i;g.offset=index-g.first;return;
  }
 }
}
void shiftCore(int delta){int n=groups.size();current=(current+n+delta)%n;}
void step(int delta){auto& g=groups[current];g.offset=g.index(delta)-g.first;}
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
 games.clear();groups.clear();current=0;statusText.clear();map<string,string> overrides;
 try{
  ifstream f(root+"/games.json");
  if(f){
   const auto doc=nlohmann::ordered_json::parse(f);
   if(!doc.is_object())throw runtime_error("Expected a folder map");
   for(auto it=doc.begin();it!=doc.end();++it){
    const auto& item=it.value();
    if(!item.is_object()){statusText="Check games.json  /  Invalid entry skipped";continue;}
    string key=folded(it.key());
    if(item.contains("rom"))overrides.emplace(key,item.at("rom").is_string()?folded(item.at("rom").get<string>()):"");
   }
  }
 }catch(const exception&){overrides.clear();statusText="Check games.json  /  Using automatic ROM selection";}
 const auto systems=children(root,true);
 for(const auto& p:platforms){
  int first=games.size();
  for(const auto& system:systems){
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
  if(int(games.size())==first)continue;
  sort(games.begin()+first,games.end(),[](const Game& a,const Game& b){
   auto x=folded(a.title),y=folded(b.title);
   return x==y?a.rom<b.rom:x<y;
  });
  groups.push_back({p.folder,p.label,p.system,first,int(games.size())-first});
 }
 if(games.empty()&&statusText.empty())statusText="No games found  /  Add your games to the GAMES drive";
 groups.push_back({"system","System","Tools & exit",int(games.size()),2});
 games.push_back({"RetroArch","retroarch","native","",""});games.push_back({"Return to OutRun Supreme","stock","native","",""});
}
int listing(){for(auto& g:games)cout<<g.title<<'|'<<g.core<<'|'<<g.res<<'|'<<g.rom<<'|'<<g.art<<'\n';return 0;}
#ifdef LIST_ONLY
#include "controls.hpp"
int main(int argc,char** argv){
 if(argc<3)return 2;
 catalog(argv[2]);
 if(string(argv[1])=="--guides" && argc==4){
  auto data=controls::data(argv[3]);
  for(auto& game:games)if(!game.rom.empty()){
   auto g=controls::lookup(game,argv[2],data);
   cout<<nlohmann::json{game.title,g.matched,g.actions,g.tip}.dump()<<'\n';
  }
  return 0;
 }
 if(string(argv[1])=="--status"){cout<<statusText<<endl;return 0;}
 if(string(argv[1])=="--navigate" && argc==5){
  selectGame(atoi(argv[3]));
  for(char key:string(argv[4])){
   if(key=='U'||key=='D')shiftCore(key=='U'?-1:1);
   else if(key=='L'||key=='R')step(key=='L'?-1:1);
   else return 2;
  }
  cout<<groups[current].index()<<endl;
  return 0;
 }
 return listing();
}
#endif
