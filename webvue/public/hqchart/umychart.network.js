/*
   Copyright (c) 2018 jones
 
    http://www.apache.org/licenses/LICENSE-2.0

   开源项目 https://github.com/jones2000/HQChart
 
   jones_2000@163.com

   数据请求分装 可以根据不同的平台 替换网络请求模块
*/

function JSNetwork()
{

}

/*
JSNetwork.HttpRequest=function(obj) //对请求进行封装
{
    $.ajax(
        { 
            url: obj.url, data: obj.data,
            type:obj.type, dataType: obj.dataType,async:obj.async, 
            success: obj.success,
            error: obj.error,
        }
    );
}
*/


JSNetwork.HttpRequest=function(obj) //对请求进行封装
{
    var ajaxOptions = {
        url: obj.url,
        type: obj.type,
        dataType: obj.dataType,
        async: obj.async,
        success: obj.success,
        error: obj.error
    };
    
    // 如果是POST请求且data存在，设置contentType为json并将数据转换为JSON字符串
    if (obj.type && obj.type.toUpperCase() === 'POST' && obj.data) {
        ajaxOptions.contentType = 'application/json; charset=utf-8';
        ajaxOptions.data = JSON.stringify(obj.data);
    } else {
        ajaxOptions.data = obj.data;
    }
    
    return $.ajax(ajaxOptions);
}

