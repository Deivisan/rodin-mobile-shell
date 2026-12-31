#include <gtk/gtkcssprovider.h>
#include <glib-object.h>
#include <stdio.h>
static int errors;
static void error(GtkCssProvider *provider,GtkCssSection *section,GError *err,gpointer unused) {
  fprintf(stderr,"%s\n",err->message);
  ++errors;
}
int main(int argc,char **argv){
  if(argc!=2)return 2;
  GtkCssProvider*p=gtk_css_provider_new();
  g_signal_connect(p,"parsing-error",G_CALLBACK(error),NULL);
  GError*err=NULL;
  if(!gtk_css_provider_load_from_path(p,argv[1],&err))return 1;
  g_object_unref(p);
  if(errors)return 1;
  puts("GtkCssProvider parsed actual panel stylesheet");
  return 0;
}
