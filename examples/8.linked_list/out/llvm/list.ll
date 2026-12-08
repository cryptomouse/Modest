target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: list

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'list' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'list' --
; -- strings --
@.str1 = private constant [14 x i8] [i8 110, i8 111, i8 100, i8 101, i8 95, i8 103, i8 101, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str2 = private constant [17 x i8] [i8 110, i8 111, i8 100, i8 101, i8 95, i8 105, i8 110, i8 115, i8 101, i8 114, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
; -- endstrings --
%list_Node = type {
	ptr,
	ptr,
	ptr
}

%list_List = type {
	ptr,
	ptr,
	%Nat32
}

define ptr @list_create() {
	%1 = call ptr @malloc(%SizeT 24)
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %then_0, label %endif_0
then_0:
	ret ptr null
3:
	br label %endif_0
endif_0:
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %1, i8 0, %Nat32 24, i1 0)
	ret ptr %1
}

define %Nat32 @list_size_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret %Nat32 0
2:
	br label %endif_0
endif_0:
	%3 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%4 = load %Nat32, ptr %3
	ret %Nat32 %4
}

define ptr @list_first_node_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret ptr null
2:
	br label %endif_0
endif_0:
	%3 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	%4 = load ptr, ptr %3
	ret ptr %4
}

define ptr @list_last_node_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret ptr null
2:
	br label %endif_0
endif_0:
	%3 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%4 = load ptr, ptr %3
	ret ptr %4
}

define ptr @list_node_first(ptr %list, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %then_0, label %endif_0
then_0:
	ret ptr null
4:
	br label %endif_0
endif_0:
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	store ptr %new_node, ptr %5
	%6 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	store ptr %new_node, ptr %6
	%7 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%8 = load %Nat32, ptr %7
	%9 = add %Nat32 %8, 1
	store %Nat32 %9, ptr %7
	ret ptr %new_node
}

define ptr @list_node_create() {
	%1 = call ptr @malloc(%SizeT 24)
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %then_0, label %endif_0
then_0:
	ret ptr null
3:
	br label %endif_0
endif_0:
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %1, i8 0, %Nat32 24, i1 0)
	ret ptr %1
}

define ptr @list_node_next_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret ptr null
2:
	br label %endif_0
endif_0:
	%3 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 0
	%4 = load ptr, ptr %3
	ret ptr %4
}

define ptr @list_node_prev_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret ptr null
2:
	br label %endif_0
endif_0:
	%3 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 1
	%4 = load ptr, ptr %3
	ret ptr %4
}

define ptr @list_node_data_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret ptr null
2:
	br label %endif_0
endif_0:
	%3 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 2
	%4 = load ptr, ptr %3
	ret ptr %4
}

define void @list_node_insert_right(ptr %left, ptr %new_right) {
	;printf("node_insert_right\n")
	%1 = getelementptr %list_Node, ptr %left, %Int32 0, %Int32 0
	%2 = load ptr, ptr %1
	%3 = getelementptr %list_Node, ptr %left, %Int32 0, %Int32 0
	store ptr %new_right, ptr %3
; if_0
	%4 = icmp ne ptr %2, null
	br %Bool %4, label %then_0, label %endif_0
then_0:
	%5 = getelementptr %list_Node, ptr %2, %Int32 0, %Int32 1
	store ptr %new_right, ptr %5
	br label %endif_0
endif_0:
	%6 = getelementptr %list_Node, ptr %new_right, %Int32 0, %Int32 0
	store ptr %2, ptr %6
	%7 = getelementptr %list_Node, ptr %new_right, %Int32 0, %Int32 1
	store ptr %left, ptr %7
	ret void
}

define ptr @list_node_get(ptr %list, %Int32 %pos) {
	%node = alloca ptr, align 8
	%i = alloca %Nat32, align 4
	%i.2 = alloca %Nat32, align 4
; if_0
	%1 = icmp eq ptr %list, null
	%2 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%3 = load %Nat32, ptr %2
	%4 = icmp eq %Nat32 %3, 0
	%5 = or %Bool %1, %4
	br %Bool %5, label %then_0, label %endif_0
then_0:
	ret ptr null
6:
	br label %endif_0
endif_0:
	%7 = call %Int (ptr, ...) @printf(ptr @.str1, %Int32 %pos)
	store ptr null, ptr %node
; if_1
	%8 = icmp sge %Int32 %pos, 0
	br %Bool %8, label %then_1, label %else_1
then_1:
	%9 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	%10 = load ptr, ptr %9
	store ptr %10, ptr %node
	%11 = icmp slt %Int32 %pos, 0
	%12 = sub %Int32 0, %pos
	%13 = select %Bool %11, %Int32 %12, %Int32 %pos
	%14 = bitcast %Int32 %13 to %Nat32
; if_2
	%15 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%16 = load %Nat32, ptr %15
	%17 = icmp ugt %Nat32 %14, %16
	br %Bool %17, label %then_2, label %endif_2
then_2:
	ret ptr null
18:
	br label %endif_2
endif_2:
	store %Nat32 0, ptr %i
; while_1
	br label %again_1
again_1:
	%19 = load %Nat32, ptr %i
	%20 = icmp ult %Nat32 %19, %14
	br %Bool %20, label %body_1, label %break_1
body_1:
	%21 = load ptr, ptr %node
	%22 = getelementptr %list_Node, ptr %21, %Int32 0, %Int32 0
	%23 = load ptr, ptr %22
	store ptr %23, ptr %node
	%24 = load %Nat32, ptr %i
	%25 = add %Nat32 %24, 1
	store %Nat32 %25, ptr %i
	br label %again_1
break_1:
	br label %endif_1
else_1:
	%26 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%27 = load ptr, ptr %26
	store ptr %27, ptr %node
	%28 = sub %Int32 0, %pos
	%29 = icmp slt %Int32 %28, 0
	%30 = sub %Int32 0, %28
	%31 = select %Bool %29, %Int32 %30, %Int32 %28
	%32 = bitcast %Int32 %31 to %Nat32
	%33 = sub %Nat32 %32, 1
; if_3
	%34 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%35 = load %Nat32, ptr %34
	%36 = icmp ugt %Nat32 %33, %35
	br %Bool %36, label %then_3, label %endif_3
then_3:
	ret ptr null
37:
	br label %endif_3
endif_3:
	store %Nat32 0, ptr %i.2
; while_2
	br label %again_2
again_2:
	%38 = load %Nat32, ptr %i.2
	%39 = icmp ult %Nat32 %38, %33
	br %Bool %39, label %body_2, label %break_2
body_2:
	%40 = load ptr, ptr %node
	%41 = getelementptr %list_Node, ptr %40, %Int32 0, %Int32 1
	%42 = load ptr, ptr %41
	store ptr %42, ptr %node
	%43 = load %Nat32, ptr %i.2
	%44 = add %Nat32 %43, 1
	store %Nat32 %44, ptr %i.2
	br label %again_2
break_2:
	br label %endif_1
endif_1:
	%45 = load ptr, ptr %node
	ret ptr %45
}

define ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %then_0, label %endif_0
then_0:
	ret ptr null
4:
	br label %endif_0
endif_0:
	%5 = call %Int (ptr, ...) @printf(ptr @.str2, %Int32 %pos)
	%6 = call ptr @list_node_get(ptr %list, %Int32 %pos)
; if_1
	%7 = icmp eq ptr %6, null
	br %Bool %7, label %then_1, label %endif_1
then_1:
	ret ptr null
8:
	br label %endif_1
endif_1:
	%9 = call ptr @list_node_prev_get(ptr %6)
; if_2
	%10 = icmp eq ptr %9, null
	br %Bool %10, label %then_2, label %endif_2
then_2:
	ret ptr null
11:
	br label %endif_2
endif_2:
	call void @list_node_insert_right(ptr %9, ptr %new_node)
	%12 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%13 = load %Nat32, ptr %12
	%14 = add %Nat32 %13, 1
	store %Nat32 %14, ptr %12
	ret ptr %new_node
}

define ptr @list_node_append(ptr %list, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %then_0, label %endif_0
then_0:
	ret ptr null
4:
	br label %endif_0
endif_0:
; if_1
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%6 = load ptr, ptr %5
	%7 = icmp eq ptr %6, null
	br %Bool %7, label %then_1, label %else_1
then_1:
	%8 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	store ptr %new_node, ptr %8
	br label %endif_1
else_1:
	%9 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%10 = load ptr, ptr %9
	call void @list_node_insert_right(ptr %10, ptr %new_node)
	br label %endif_1
endif_1:
	%11 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	store ptr %new_node, ptr %11
	%12 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%13 = load %Nat32, ptr %12
	%14 = add %Nat32 %13, 1
	store %Nat32 %14, ptr %12
	ret ptr %new_node
}

define ptr @list_insert(ptr %list, %Int32 %pos, ptr %data) {
	%1 = call ptr @list_node_create()
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %then_0, label %endif_0
then_0:
	ret ptr null
3:
	br label %endif_0
endif_0:
	%4 = getelementptr %list_Node, ptr %1, %Int32 0, %Int32 2
	store ptr %data, ptr %4
	%5 = call ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %1)
	ret ptr %5
}

define ptr @list_append(ptr %list, ptr %data) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %then_0, label %endif_0
then_0:
	ret ptr null
2:
	br label %endif_0
endif_0:
	%3 = call ptr @list_node_create()
; if_1
	%4 = icmp eq ptr %3, null
	br %Bool %4, label %then_1, label %endif_1
then_1:
	ret ptr null
5:
	br label %endif_1
endif_1:
	%6 = getelementptr %list_Node, ptr %3, %Int32 0, %Int32 2
	store ptr %data, ptr %6
	%7 = call ptr @list_node_append(ptr %list, ptr %3)
; if_2
	%8 = icmp eq ptr %7, null
	br %Bool %8, label %then_2, label %endif_2
then_2:
	call void @free(ptr %3)
	ret ptr null
9:
	br label %endif_2
endif_2:
	ret ptr %7
}
