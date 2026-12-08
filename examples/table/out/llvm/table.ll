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

; MODULE: table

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
; from included string
declare ptr @memset(ptr %mem, %Int %c, %SizeT %n)
declare ptr @memcpy(ptr %dst, ptr %src, %SizeT %len)
declare ptr @memmove(ptr %dst, ptr %src, %SizeT %n)
declare %Int @memcmp(ptr %p0, ptr %p1, %SizeT %num)
declare %SizeT @strlen(ptr %s)
declare %Int @strcmp(ptr %s1, ptr %s2)
declare %Int @strncmp(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strcpy(ptr %dst, ptr %src)
declare ptr @strncpy(ptr %dst, ptr %src, %SizeT %n)
declare ptr @strcat(ptr %s1, ptr %s2)
declare ptr @strncat(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strerror(%Int %error)
declare %SizeT @strcspn(ptr %str1, ptr %str2)
; -- end print includes --
; -- print imports 'table' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'table' --
; -- strings --
@.str1 = private constant [2 x i8] [i8 124, i8 0]
@.str2 = private constant [4 x i8] [i8 32, i8 37, i8 115, i8 0]
@.str3 = private constant [2 x i8] [i8 32, i8 0]
@.str4 = private constant [3 x i8] [i8 124, i8 10, i8 0]
@.str5 = private constant [2 x i8] [i8 43, i8 0]
@.str6 = private constant [2 x i8] [i8 45, i8 0]
@.str7 = private constant [3 x i8] [i8 43, i8 10, i8 0]
; -- endstrings --
%table_Row = type [0 x ptr]
%table_Table = type {
	ptr,
	ptr,
	%Nat32,
	%Nat32,
	%Bool
}

define void @table_print(ptr %table) {
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	%.tmp3 = alloca ptr
	%.tmp4 = alloca ptr
	%.tmp5 = alloca ptr
	%.tmp6 = alloca ptr
	%.tmp7 = alloca ptr
	store %Nat32 0, ptr %i
	store %Nat32 0, ptr %j
	%1 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%2 = load %Nat32, ptr %1
	%3 = zext %Nat32 %2 to %Size
	%4 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%5 = load %Nat32, ptr %4
	%6 = zext %Nat32 %5 to %Size
	%7 = mul %Size 1, 1
	%8 = mul %Size %6, 1
	%9 = mul %Size %6, 8
	%10 = mul %Size %3, %8
	%11 = mul %Size %3, %9
	%12 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 1
	%13 = load ptr, ptr %12
	%14 = mul %Size 1, 1
	%15 = mul %Size %6, 1
	%16 = mul %Size %6, 8
	%17 = mul %Size %3, %15
	%18 = mul %Size %3, %16
	%19 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%20 = load %Nat32, ptr %19
	%21 = zext %Nat32 %20 to %Size
	%22 = mul %Size %21, 1
	%23 = mul %Size %21, 4
	%24 = alloca %Nat32, %Size %22, align 4
	%25 = mul %Size %21, 1
	%26 = mul %Size %21, 4
	%27 = trunc %Size %26 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %24, i8 0, %Nat32 %27, i1 0)

	;
	; calculate max length (in chars) of column
	;
; if_0
	%28 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%29 = load ptr, ptr %28
	%30 = icmp ne ptr %29, null
	br %Bool %30, label %then_0, label %endif_0
then_0:
	store %Nat32 0, ptr %i
; while_1
	br label %again_1
again_1:
	%31 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%32 = load %Nat32, ptr %i
	%33 = load %Nat32, ptr %31
	%34 = icmp ult %Nat32 %32, %33
	br %Bool %34, label %body_1, label %break_1
body_1:
	%35 = call ptr @llvm.stacksave()
	store ptr %35, ptr %.tmp3
	%36 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%37 = load ptr, ptr %36
	%38 = load %Nat32, ptr %i
	%39 = bitcast %Nat32 %38 to %Nat32
	%40 = getelementptr %table_Row, ptr %37, %Int32 0, %Nat32 %39
	%41 = load ptr, ptr %40
	%42 = call %SizeT @strlen(ptr %41)
	%43 = trunc %SizeT %42 to %Nat32
; if_1
	%44 = load %Nat32, ptr %i
	%45 = zext %Nat32 %44 to %Size
	%46 = mul %Size %45, 1
	%47 = add %Size 0, %46
	%48 = trunc %Size %47 to %Nat32
	%49 = getelementptr %Nat32, ptr %24, %Nat32 %48
	%50 = load %Nat32, ptr %49
	%51 = icmp ugt %Nat32 %43, %50
	br %Bool %51, label %then_1, label %endif_1
then_1:
	%52 = load %Nat32, ptr %i
	%53 = zext %Nat32 %52 to %Size
	%54 = mul %Size %53, 1
	%55 = add %Size 0, %54
	%56 = trunc %Size %55 to %Nat32
	%57 = getelementptr %Nat32, ptr %24, %Nat32 %56
	store %Nat32 %43, ptr %57
	br label %endif_1
endif_1:
	%58 = load %Nat32, ptr %i
	%59 = add %Nat32 %58, 1
	store %Nat32 %59, ptr %i
	%60 = load ptr, ptr %.tmp3
	call void @llvm.stackrestore(ptr %60)
	br label %again_1
break_1:
	br label %endif_0
endif_0:
	store %Nat32 0, ptr %i
; while_2
	br label %again_2
again_2:
	%61 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%62 = load %Nat32, ptr %i
	%63 = load %Nat32, ptr %61
	%64 = icmp ult %Nat32 %62, %63
	br %Bool %64, label %body_2, label %break_2
body_2:
	%65 = call ptr @llvm.stacksave()
	store ptr %65, ptr %.tmp4
	store %Nat32 0, ptr %j
; while_3
	br label %again_3
again_3:
	%66 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%67 = load %Nat32, ptr %j
	%68 = load %Nat32, ptr %66
	%69 = icmp ult %Nat32 %67, %68
	br %Bool %69, label %body_3, label %break_3
body_3:
	%70 = call ptr @llvm.stacksave()
	store ptr %70, ptr %.tmp5
	%71 = load %Nat32, ptr %i
	%72 = load %Nat32, ptr %j
	%73 = zext %Nat32 %71 to %Size
	%74 = mul %Size 1, 1
	%75 = mul %Size %6, 1
	%76 = mul %Size %6, 8
	%77 = mul %Size %73, %75
	%78 = add %Size 0, %77
	%79 = zext %Nat32 %72 to %Size
	%80 = mul %Size 1, 1
	%81 = mul %Size %79, 1
	%82 = add %Size %78, %81
	%83 = trunc %Size %82 to %Nat32
	%84 = getelementptr ptr, ptr %13, %Nat32 %83
	%85 = load ptr, ptr %84
	%86 = call %SizeT @strlen(ptr %85)
	%87 = trunc %SizeT %86 to %Nat32
; if_2
	%88 = load %Nat32, ptr %j
	%89 = zext %Nat32 %88 to %Size
	%90 = mul %Size %89, 1
	%91 = add %Size 0, %90
	%92 = trunc %Size %91 to %Nat32
	%93 = getelementptr %Nat32, ptr %24, %Nat32 %92
	%94 = load %Nat32, ptr %93
	%95 = icmp ugt %Nat32 %87, %94
	br %Bool %95, label %then_2, label %endif_2
then_2:
	%96 = load %Nat32, ptr %j
	%97 = zext %Nat32 %96 to %Size
	%98 = mul %Size %97, 1
	%99 = add %Size 0, %98
	%100 = trunc %Size %99 to %Nat32
	%101 = getelementptr %Nat32, ptr %24, %Nat32 %100
	store %Nat32 %87, ptr %101
	br label %endif_2
endif_2:
	%102 = load %Nat32, ptr %j
	%103 = add %Nat32 %102, 1
	store %Nat32 %103, ptr %j
	%104 = load ptr, ptr %.tmp5
	call void @llvm.stackrestore(ptr %104)
	br label %again_3
break_3:
	%105 = load %Nat32, ptr %i
	%106 = add %Nat32 %105, 1
	store %Nat32 %106, ptr %i
	%107 = load ptr, ptr %.tmp4
	call void @llvm.stackrestore(ptr %107)
	br label %again_2
break_2:
	store %Nat32 0, ptr %i
; while_4
	br label %again_4
again_4:
	%108 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%109 = load %Nat32, ptr %i
	%110 = load %Nat32, ptr %108
	%111 = icmp ult %Nat32 %109, %110
	br %Bool %111, label %body_4, label %break_4
body_4:
	%112 = call ptr @llvm.stacksave()
	store ptr %112, ptr %.tmp6
	%113 = load %Nat32, ptr %i
	%114 = zext %Nat32 %113 to %Size
	%115 = mul %Size %114, 1
	%116 = add %Size 0, %115
	%117 = trunc %Size %116 to %Nat32
	%118 = getelementptr %Nat32, ptr %24, %Nat32 %117
	%119 = load %Nat32, ptr %i
	%120 = zext %Nat32 %119 to %Size
	%121 = mul %Size %120, 1
	%122 = add %Size 0, %121
	%123 = trunc %Size %122 to %Nat32
	%124 = getelementptr %Nat32, ptr %24, %Nat32 %123
	%125 = load %Nat32, ptr %124
	%126 = add %Nat32 %125, 2
	store %Nat32 %126, ptr %118
	%127 = load %Nat32, ptr %i
	%128 = add %Nat32 %127, 1
	store %Nat32 %128, ptr %i
	%129 = load ptr, ptr %.tmp6
	call void @llvm.stackrestore(ptr %129)
	br label %again_4
break_4:

	;
	; print table
	;
	%130 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%131 = load %Nat32, ptr %130
	call void @separator(ptr %24, %Nat32 %131)
; if_3
	%132 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%133 = load ptr, ptr %132
	%134 = icmp ne ptr %133, null
	br %Bool %134, label %then_3, label %endif_3
then_3:
	%135 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%136 = load ptr, ptr %135
	%137 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%138 = load %Nat32, ptr %137
	call void @printRow(ptr %136, ptr %24, %Nat32 %138)
	%139 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%140 = load %Nat32, ptr %139
	call void @separator(ptr %24, %Nat32 %140)
	br label %endif_3
endif_3:
	store %Nat32 0, ptr %i
; while_5
	br label %again_5
again_5:
	%141 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%142 = load %Nat32, ptr %i
	%143 = load %Nat32, ptr %141
	%144 = icmp ult %Nat32 %142, %143
	br %Bool %144, label %body_5, label %break_5
body_5:
	%145 = call ptr @llvm.stacksave()
	store ptr %145, ptr %.tmp7
	%146 = load %Nat32, ptr %i
	%147 = zext %Nat32 %146 to %Size
	%148 = mul %Size 1, 1
	%149 = mul %Size %6, 1
	%150 = mul %Size %6, 8
	%151 = mul %Size %147, %149
	%152 = add %Size 0, %151
	%153 = trunc %Size %152 to %Nat32
	%154 = getelementptr ptr, ptr %13, %Nat32 %153
	%155 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%156 = load %Nat32, ptr %155
	call void @printRow(ptr %154, ptr %24, %Nat32 %156)
; if_4
	%157 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 4
	%158 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%159 = load %Nat32, ptr %158
	%160 = sub %Nat32 %159, 1
	%161 = load %Nat32, ptr %i
	%162 = icmp ult %Nat32 %161, %160
	%163 = load %Bool, ptr %157
	%164 = and %Bool %163, %162
	br %Bool %164, label %then_4, label %endif_4
then_4:
	%165 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%166 = load %Nat32, ptr %165
	call void @separator(ptr %24, %Nat32 %166)
	br label %endif_4
endif_4:
	%167 = load %Nat32, ptr %i
	%168 = add %Nat32 %167, 1
	store %Nat32 %168, ptr %i
	%169 = load ptr, ptr %.tmp7
	call void @llvm.stackrestore(ptr %169)
	br label %again_5
break_5:
	%170 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%171 = load %Nat32, ptr %170
	call void @separator(ptr %24, %Nat32 %171)
	ret void
}

define internal void @printRow(ptr %raw_row, ptr %sz, %Nat32 %nCols) {
	%j = alloca %Nat32, align 4
	%.tmp2 = alloca ptr
	%len = alloca %Nat32, align 4
	%k = alloca %Nat32, align 4
	%.tmp5 = alloca ptr
	%1 = zext %Nat32 %nCols to %Size
	%2 = mul %Size 1, 1
	%3 = mul %Size %1, 1
	%4 = mul %Size %1, 8
	%5 = mul %Size 1, 1
	%6 = mul %Size %1, 1
	%7 = mul %Size %1, 8
	store %Nat32 0, ptr %j
; while_1
	br label %again_1
again_1:
	%8 = load %Nat32, ptr %j
	%9 = icmp ult %Nat32 %8, %nCols
	br %Bool %9, label %body_1, label %break_1
body_1:
	%10 = call ptr @llvm.stacksave()
	store ptr %10, ptr %.tmp2
	%11 = call %Int (ptr, ...) @printf(ptr @.str1)
	%12 = load %Nat32, ptr %j
	%13 = zext %Nat32 %12 to %Size
	%14 = mul %Size 1, 1
	%15 = mul %Size %13, 1
	%16 = add %Size 0, %15
	%17 = trunc %Size %16 to %Nat32
	%18 = getelementptr ptr, ptr %raw_row, %Nat32 %17
	%19 = load ptr, ptr %18
	%20 = call %SizeT @strlen(ptr %19)
	%21 = trunc %SizeT %20 to %Nat32
	store %Nat32 %21, ptr %len
; if_0
	%22 = getelementptr %Str8, ptr %19, %Int32 0, %Int32 0
	%23 = load %Char8, ptr %22
	%24 = icmp ne %Char8 %23, 0
	br %Bool %24, label %then_0, label %endif_0
then_0:
	%25 = load %Nat32, ptr %len
	%26 = add %Nat32 %25, 1
	store %Nat32 %26, ptr %len
	%27 = call %Int (ptr, ...) @printf(ptr @.str2, ptr %19)
	br label %endif_0
endif_0:
	store %Nat32 0, ptr %k
; while_2
	br label %again_2
again_2:
	%28 = load %Nat32, ptr %j
	%29 = bitcast %Nat32 %28 to %Nat32
	%30 = getelementptr [0 x %Nat32], ptr %sz, %Int32 0, %Nat32 %29
	%31 = load %Nat32, ptr %30
	%32 = load %Nat32, ptr %len
	%33 = sub %Nat32 %31, %32
	%34 = load %Nat32, ptr %k
	%35 = icmp ult %Nat32 %34, %33
	br %Bool %35, label %body_2, label %break_2
body_2:
	%36 = call ptr @llvm.stacksave()
	store ptr %36, ptr %.tmp5
	%37 = call %Int (ptr, ...) @printf(ptr @.str3)
	%38 = load %Nat32, ptr %k
	%39 = add %Nat32 %38, 1
	store %Nat32 %39, ptr %k
	%40 = load ptr, ptr %.tmp5
	call void @llvm.stackrestore(ptr %40)
	br label %again_2
break_2:
	%41 = load %Nat32, ptr %j
	%42 = add %Nat32 %41, 1
	store %Nat32 %42, ptr %j
	%43 = load ptr, ptr %.tmp2
	call void @llvm.stackrestore(ptr %43)
	br label %again_1
break_1:
	%44 = call %Int (ptr, ...) @printf(ptr @.str4)
	ret void
}

define internal void @separator(ptr %sz, %Nat32 %n) {
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	store %Nat32 0, ptr %i
; while_1
	br label %again_1
again_1:
	%1 = load %Nat32, ptr %i
	%2 = icmp ult %Nat32 %1, %n
	br %Bool %2, label %body_1, label %break_1
body_1:
	%3 = call %Int (ptr, ...) @printf(ptr @.str5)
	store %Nat32 0, ptr %j
; while_2
	br label %again_2
again_2:
	%4 = load %Nat32, ptr %i
	%5 = bitcast %Nat32 %4 to %Nat32
	%6 = getelementptr [0 x %Nat32], ptr %sz, %Int32 0, %Nat32 %5
	%7 = load %Nat32, ptr %j
	%8 = load %Nat32, ptr %6
	%9 = icmp ult %Nat32 %7, %8
	br %Bool %9, label %body_2, label %break_2
body_2:
	%10 = call %Int (ptr, ...) @printf(ptr @.str6)
	%11 = load %Nat32, ptr %j
	%12 = add %Nat32 %11, 1
	store %Nat32 %12, ptr %j
	br label %again_2
break_2:
	%13 = load %Nat32, ptr %i
	%14 = add %Nat32 %13, 1
	store %Nat32 %14, ptr %i
	br label %again_1
break_1:
	%15 = call %Int (ptr, ...) @printf(ptr @.str7)
	ret void
}
